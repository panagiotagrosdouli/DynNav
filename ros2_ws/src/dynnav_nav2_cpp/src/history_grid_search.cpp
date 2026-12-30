#include "dynnav_nav2_cpp/history_grid_search.hpp"

#include <algorithm>
#include <cmath>
#include <limits>
#include <map>
#include <queue>
#include <set>
#include <string>
#include <stdexcept>
#include <unordered_map>
#include <unordered_set>
#include <utility>
#include <vector>

namespace dynnav_nav2_cpp
{
namespace
{

constexpr double kEpsilon = 1.0e-12;

std::vector<std::pair<std::size_t, std::size_t>> triggerEdges(
  const HistoryHazard & hazard)
{
  if (!hazard.trigger_edges.empty()) {
    return hazard.trigger_edges;
  }
  return {{hazard.source_index, hazard.target_index}};
}

std::vector<std::size_t> closureCells(const HistoryHazard & hazard)
{
  if (!hazard.closure_indices.empty()) {
    auto cells = hazard.closure_indices;
    std::sort(cells.begin(), cells.end());
    return cells;
  }
  return {hazard.closure_index};
}

void addClosedCells(
  std::unordered_set<std::size_t> & closed,
  const HistoryHazard & hazard,
  const std::size_t current_index)
{
  for (const auto cell : closureCells(hazard)) {
    if (cell != current_index) {
      closed.insert(cell);
    }
  }
}

bool traversable(const std::uint8_t cost, const HistorySearchConfig & config)
{
  if (cost == config.unknown_cost) {
    return config.allow_unknown;
  }
  return cost < config.lethal_cost_threshold;
}

std::vector<std::size_t> neighbours4(
  const std::size_t index,
  const std::size_t width,
  const std::size_t height)
{
  const auto x = index % width;
  const auto y = index / width;
  std::vector<std::size_t> result;
  result.reserve(4);
  if (x + 1 < width) {result.push_back(index + 1);}
  if (x > 0) {result.push_back(index - 1);}
  if (y + 1 < height) {result.push_back(index + width);}
  if (y > 0) {result.push_back(index - width);}
  return result;
}

std::size_t manhattan(
  const std::size_t left,
  const std::size_t right,
  const std::size_t width)
{
  const auto lx = left % width;
  const auto ly = left / width;
  const auto rx = right % width;
  const auto ry = right / width;
  return (lx > rx ? lx - rx : rx - lx) + (ly > ry ? ly - ry : ry - ly);
}

std::uint64_t key(const std::size_t index, const std::uint64_t active_mask)
{
  if (index > std::numeric_limits<std::uint32_t>::max()) {
    throw std::invalid_argument("grid index exceeds history-state key capacity");
  }
  return (active_mask << 32U) | static_cast<std::uint64_t>(index);
}

std::size_t keyIndex(const std::uint64_t value)
{
  return static_cast<std::size_t>(value & 0xffffffffULL);
}

std::uint64_t keyMask(const std::uint64_t value)
{
  return value >> 32U;
}

bool reachesSafe(
  const std::size_t width,
  const std::size_t height,
  const std::vector<std::uint8_t> & costs,
  const std::size_t current,
  const std::unordered_set<std::size_t> & safe,
  const std::unordered_set<std::size_t> & closed,
  const HistorySearchConfig & config)
{
  if (!traversable(costs[current], config) || closed.count(current) > 0U) {return false;}
  if (safe.count(current) > 0U) {
    return true;
  }
  std::queue<std::size_t> frontier;
  std::vector<bool> visited(costs.size(), false);
  frontier.push(current);
  visited[current] = true;
  while (!frontier.empty()) {
    const auto cell = frontier.front();
    frontier.pop();
    for (const auto next : neighbours4(cell, width, height)) {
      if (visited[next] || closed.count(next) > 0U || !traversable(costs[next], config)) {
        continue;
      }
      if (safe.count(next) > 0U) {
        return true;
      }
      visited[next] = true;
      frontier.push(next);
    }
  }
  return false;
}

struct ScenarioReachability
{
  std::vector<bool> closed;
  std::vector<bool> reachable;
};

class CachedHistoryReturnOracle
{
public:
  CachedHistoryReturnOracle(
    const std::size_t width,
    const std::size_t height,
    const std::vector<std::uint8_t> & costs,
    const std::vector<std::size_t> & safe_indices,
    const std::vector<HistoryHazard> & hazards,
    const HistorySearchConfig & config)
  : width_(width),
    height_(height),
    costs_(costs),
    safe_indices_(safe_indices),
    hazards_(hazards),
    config_(config),
    safe_(safe_indices.begin(), safe_indices.end())
  {}

  double exact(const std::size_t current, const std::uint64_t active_mask)
  {
    if (active_mask == 0U) {
      return connected(current, 0U) ? 1.0 : 0.0;
    }

    std::vector<std::size_t> active_indices;
    for (std::size_t i = 0; i < hazards_.size(); ++i) {
      if ((active_mask & (1ULL << i)) != 0U) {
        active_indices.push_back(i);
      }
    }

    const std::uint64_t realization_count = 1ULL << active_indices.size();
    double probability = 0.0;
    for (std::uint64_t realization = 0; realization < realization_count; ++realization) {
      double mass = 1.0;
      std::uint64_t scenario_mask = 0U;
      for (std::size_t bit = 0; bit < active_indices.size(); ++bit) {
        const auto hazard_index = active_indices[bit];
        const auto & hazard = hazards_[hazard_index];
        const bool closes = (realization & (1ULL << bit)) != 0U;
        mass *= closes ? hazard.closure_probability : (1.0 - hazard.closure_probability);
        if (closes) {
          scenario_mask |= (1ULL << hazard_index);
        }
      }
      if (mass > 0.0 && connected(current, scenario_mask)) {
        probability += mass;
      }
    }
    return std::clamp(probability, 0.0, 1.0);
  }

  double robust(const std::size_t current, const std::uint64_t active_mask)
  {
    if (!config_.robust_pairwise_dependence) {
      return exact(current, active_mask);
    }

    std::vector<std::size_t> active_indices;
    for (std::size_t i = 0; i < hazards_.size(); ++i) {
      if ((active_mask & (1ULL << i)) != 0U) {
        active_indices.push_back(i);
      }
    }
    if (active_indices.size() <= 1U) {
      return exact(current, active_mask);
    }
    if (active_indices.size() != 2U) {
      throw std::invalid_argument(
              "robust pairwise return probability requires at most two active hazards");
    }

    const auto first_index = active_indices[0];
    const auto second_index = active_indices[1];
    const auto & first = hazards_[first_index];
    const auto & second = hazards_[second_index];
    const double p_first = first.closure_probability;
    const double p_second = second.closure_probability;
    const double frechet_lower = std::max(0.0, p_first + p_second - 1.0);
    const double frechet_upper = std::min(p_first, p_second);
    const double q_lower = std::max(frechet_lower, config_.pairwise_joint_lower);
    const double q_upper = std::min(frechet_upper, config_.pairwise_joint_upper);
    if (q_lower > q_upper + kEpsilon) {
      throw std::invalid_argument("active pairwise ambiguity set is infeasible");
    }

    const std::uint64_t first_mask = 1ULL << first_index;
    const std::uint64_t second_mask = 1ULL << second_index;
    const double f00 = connected(current, 0U) ? 1.0 : 0.0;
    const double f10 = connected(current, first_mask) ? 1.0 : 0.0;
    const double f01 = connected(current, second_mask) ? 1.0 : 0.0;
    const double f11 = connected(current, first_mask | second_mask) ? 1.0 : 0.0;
    const double interaction = f00 - f10 - f01 + f11;
    const double q = interaction < 0.0 ? q_upper : q_lower;
    const double p00 = 1.0 - p_first - p_second + q;
    const double p10 = p_first - q;
    const double p01 = p_second - q;
    const double p11 = q;
    return std::clamp(f00 * p00 + f10 * p10 + f01 * p01 + f11 * p11, 0.0, 1.0);
  }

private:
  const ScenarioReachability & scenario(const std::uint64_t scenario_mask)
  {
    const auto existing = scenario_cache_.find(scenario_mask);
    if (existing != scenario_cache_.end()) {
      return existing->second;
    }

    ScenarioReachability data;
    data.closed.assign(costs_.size(), false);
    data.reachable.assign(costs_.size(), false);
    for (std::size_t i = 0; i < hazards_.size(); ++i) {
      if ((scenario_mask & (1ULL << i)) == 0U) {
        continue;
      }
      for (const auto cell : closureCells(hazards_[i])) {
        data.closed[cell] = true;
      }
    }

    std::queue<std::size_t> frontier;
    for (const auto safe_cell : safe_indices_) {
      if (data.closed[safe_cell] || !traversable(costs_[safe_cell], config_)) {
        continue;
      }
      if (!data.reachable[safe_cell]) {
        data.reachable[safe_cell] = true;
        frontier.push(safe_cell);
      }
    }

    while (!frontier.empty()) {
      const auto cell = frontier.front();
      frontier.pop();
      for (const auto next : neighbours4(cell, width_, height_)) {
        if (data.reachable[next] || data.closed[next] || !traversable(costs_[next], config_)) {
          continue;
        }
        data.reachable[next] = true;
        frontier.push(next);
      }
    }

    return scenario_cache_.emplace(scenario_mask, std::move(data)).first->second;
  }

  bool connected(const std::size_t current, const std::uint64_t scenario_mask)
  {
    if (safe_.count(current) > 0U) {
      return true;
    }
    const auto & data = scenario(scenario_mask);
    if (!data.closed[current]) {
      return data.reachable[current];
    }

    // Match the public oracle convention: a closure at the robot's current
    // cell is conditioned usable at the decision instant. All other cells in
    // the same closure footprint remain blocked.
    for (const auto next : neighbours4(current, width_, height_)) {
      if (data.reachable[next]) {
        return true;
      }
    }
    return false;
  }

  std::size_t width_;
  std::size_t height_;
  const std::vector<std::uint8_t> & costs_;
  const std::vector<std::size_t> & safe_indices_;
  const std::vector<HistoryHazard> & hazards_;
  const HistorySearchConfig & config_;
  std::unordered_set<std::size_t> safe_;
  std::unordered_map<std::uint64_t, ScenarioReachability> scenario_cache_;
};

std::uint64_t activatedAfter(
  const std::size_t source,
  const std::size_t target,
  const std::vector<HistoryHazard> & hazards,
  std::uint64_t mask)
{
  for (std::size_t i = 0; i < hazards.size(); ++i) {
    for (const auto & edge : triggerEdges(hazards[i])) {
      if (edge.first == source && edge.second == target) {
        mask |= (1ULL << i);
        break;
      }
    }
  }
  return mask;
}

struct QueueEntry
{
  double priority{0.0};
  double cost{0.0};
  std::uint64_t state_key{0};
  std::size_t order{0};
};

struct GreaterPriority
{
  bool operator()(const QueueEntry & left, const QueueEntry & right) const
  {
    if (left.priority != right.priority) {
      return left.priority > right.priority;
    }
    return left.order > right.order;
  }
};

// Return probability with connectivity supplied by the caller, so the public
// oracle and the cached search share one definition of the event semantics.
double returnProbabilityWith(
  const std::size_t current_index,
  const std::vector<HistoryHazard> & hazards,
  const std::uint64_t active_mask,
  const HistorySearchConfig & config,
  const std::function<bool(const std::unordered_set<std::size_t> &)> & reaches)
{
  // Identical canonical closure footprints are one latent event even if
  // several trigger bits are active. Distinct footprints retain distinct events.
  std::map<std::vector<std::size_t>, double> active_events;
  std::unordered_set<std::size_t> active_cells;
  for (std::size_t i = 0; i < hazards.size(); ++i) {
    if ((active_mask & (1ULL << i)) == 0U) {continue;}
    const auto footprint = closureCells(hazards[i]);
    active_events[footprint] = hazards[i].closure_probability;
    active_cells.insert(footprint.begin(), footprint.end());
  }
  std::vector<std::pair<std::vector<std::size_t>, double>> events(
    active_events.begin(), active_events.end());

  if (!config.joint_outcomes.empty()) {
    double mass_open = 0.0;
    double mass_return = 0.0;
    for (const auto & outcome : config.joint_outcomes) {
      if (outcome.probability == 0.0) {continue;}
      std::unordered_set<std::size_t> closed;
      for (const auto cell : outcome.closed_indices) {
        if (active_cells.count(cell) > 0U) {closed.insert(cell);}
      }
      // Only an activated event at the occupied cell is observed open.
      // Unlike independent omission, correlated conditioning changes other masses.
      if (closed.count(current_index) > 0U) {continue;}
      mass_open += outcome.probability;
      if (reaches(closed)) {
        mass_return += outcome.probability;
      }
    }
    if (mass_open <= 0.0) {
      throw std::invalid_argument("cannot condition current cell open: zero probability");
    }
    return std::clamp(mass_return / mass_open, 0.0, 1.0);
  }
  if (active_events.empty()) {
    return reaches({}) ? 1.0 : 0.0;
  }
  const std::uint64_t realization_count = 1ULL << events.size();
  double probability = 0.0;
  for (std::uint64_t realization = 0; realization < realization_count; ++realization) {
    double mass = 1.0;
    std::unordered_set<std::size_t> closed;
    for (std::size_t bit = 0; bit < events.size(); ++bit) {
      const auto & [footprint, closure_probability] = events[bit];
      const bool closes = (realization & (1ULL << bit)) != 0U;
      mass *= closes ? closure_probability : (1.0 - closure_probability);
      if (closes) {
        for (const auto cell : footprint) {
          if (cell != current_index) {closed.insert(cell);}
        }
      }
    }
    if (mass <= 0.0) {continue;}
    if (reaches(closed)) {
      probability += mass;
    }
  }
  return std::clamp(probability, 0.0, 1.0);
}

// Cells that can reach a safe cell for one set of closed cells. The grid is
// undirected, so one flood from the safe cells answers every query cell.
class SafeReachabilityCache
{
public:
  SafeReachabilityCache(
    const std::size_t width,
    const std::size_t height,
    const std::vector<std::uint8_t> & costs,
    const std::vector<std::size_t> & safe_indices,
    const HistorySearchConfig & config)
  : width_(width), height_(height), costs_(costs), safe_indices_(safe_indices), config_(config) {}

  bool reaches(const std::size_t cell, const std::unordered_set<std::size_t> & closed)
  {
    std::vector<std::size_t> id(closed.begin(), closed.end());
    std::sort(id.begin(), id.end());
    auto found = floods_.find(id);
    if (found == floods_.end()) {
      std::vector<bool> reachable(costs_.size(), false);
      std::queue<std::size_t> frontier;
      const auto visit = [&](const std::size_t next) {
          if (reachable[next] || closed.count(next) > 0U || !traversable(costs_[next], config_)) {return;}
          reachable[next] = true;
          frontier.push(next);
        };
      for (const auto safe : safe_indices_) {visit(safe);}
      while (!frontier.empty()) {
        const auto current = frontier.front();
        frontier.pop();
        for (const auto next : neighbours4(current, width_, height_)) {visit(next);}
      }
      found = floods_.emplace(std::move(id), std::move(reachable)).first;
    }
    return found->second[cell];
  }

private:
  std::size_t width_;
  std::size_t height_;
  const std::vector<std::uint8_t> & costs_;
  const std::vector<std::size_t> & safe_indices_;
  const HistorySearchConfig & config_;
  std::map<std::vector<std::size_t>, std::vector<bool>> floods_;
};

}  // namespace

std::vector<HistoryJointOutcome> parseHistoryJointOutcomes(
  const std::string & raw, const std::size_t width, const std::size_t height)
{
  if (raw.empty()) {return {};}
  if (width == 0U || height == 0U || width > std::numeric_limits<std::size_t>::max() / height) {
    throw std::invalid_argument("invalid joint grid dimensions");
  }
  // Reject empty fields, trailing separators and partially parsed numbers.
  const auto splitStrict = [](const std::string & value, char delimiter) {
      std::vector<std::string> fields;
      std::size_t begin = 0U;
      while (true) {
        const auto end = value.find(delimiter, begin);
        const auto field = value.substr(begin, end - begin);
        if (field.empty()) {throw std::invalid_argument("empty joint outcome field");}
        fields.push_back(field);
        if (end == std::string::npos) {break;}
        begin = end + 1U;
      }
      return fields;
    };
  const auto coordinate = [](const std::string & value) {
      if (value.empty() || value.find_first_not_of("0123456789") != std::string::npos) {
        throw std::invalid_argument("joint cell coordinate must be an unsigned integer");
      }
      const auto number = std::stoull(value);
      if (number > std::numeric_limits<std::size_t>::max()) {
        throw std::out_of_range("joint cell coordinate overflow");
      }
      return static_cast<std::size_t>(number);
    };
  std::vector<HistoryJointOutcome> outcomes;
  for (const auto & row : splitStrict(raw, ';')) {
    const auto fields = splitStrict(row, '@');
    if (fields.size() != 2U) {throw std::invalid_argument("joint outcome must be cells@mass");}
    HistoryJointOutcome outcome;
    std::size_t consumed = 0U;
    outcome.probability = std::stod(fields[1], &consumed);
    if (consumed != fields[1].size() || !std::isfinite(outcome.probability) ||
      outcome.probability < 0.0)
    {
      throw std::invalid_argument("invalid joint outcome mass");
    }
    if (fields[0] != "none") {
      for (const auto & cell : splitStrict(fields[0], ',')) {
        const auto xy = splitStrict(cell, ':');
        if (xy.size() != 2U) {throw std::invalid_argument("joint cell must be x:y");}
        const auto x = coordinate(xy[0]);
        const auto y = coordinate(xy[1]);
        if (x >= width || y >= height) {throw std::out_of_range("joint cell outside grid");}
        outcome.closed_indices.push_back(y * width + x);
      }
    }
    outcomes.push_back(std::move(outcome));
  }
  return outcomes;
}

void validateHistorySearchInputs(
  const std::size_t width,
  const std::size_t height,
  const std::vector<std::uint8_t> & costs,
  const std::vector<std::size_t> & safe_indices,
  const std::vector<HistoryHazard> & hazards,
  const HistorySearchConfig & config)
{
  if (width == 0 || height == 0 || width > std::numeric_limits<std::size_t>::max() / height ||
    costs.size() != width * height || costs.size() > std::numeric_limits<std::uint32_t>::max())
  {
    throw std::invalid_argument("grid dimensions do not match the cost array");
  }
  if (config.lethal_cost_threshold == 0 || config.lethal_cost_threshold >= config.unknown_cost) {
    throw std::invalid_argument("lethal_cost_threshold must be in [1, unknown_cost)");
  }
  if (!std::isfinite(config.neutral_cost) || config.neutral_cost <= 0.0) {
    throw std::invalid_argument("neutral_cost must be finite and positive");
  }
  if (!std::isfinite(config.recoverability_weight) || config.recoverability_weight < 0.0) {
    throw std::invalid_argument("recoverability_weight must be finite and non-negative");
  }
  if (!std::isfinite(config.minimum_return_probability) ||
    (config.minimum_return_probability != -1.0 &&
    (config.minimum_return_probability < 0.0 || config.minimum_return_probability > 1.0)))
  {
    throw std::invalid_argument("minimum_return_probability must be -1 or in [0,1]");
  }
  if (!std::isfinite(config.pairwise_joint_lower) ||
    !std::isfinite(config.pairwise_joint_upper) ||
    config.pairwise_joint_lower < 0.0 ||
    config.pairwise_joint_upper > 1.0 ||
    config.pairwise_joint_lower > config.pairwise_joint_upper)
  {
    throw std::invalid_argument("pairwise joint bounds must satisfy 0 <= lower <= upper <= 1");
  }
  if (config.robust_pairwise_dependence && hazards.size() > 2U) {
    throw std::invalid_argument(
            "robust pairwise history mode currently supports at most two hazards");
  }
  if (config.robust_pairwise_dependence && !config.joint_outcomes.empty()) {
    throw std::invalid_argument("explicit joint law and pairwise ambiguity are mutually exclusive");
  }
  if (hazards.size() > config.max_hazard_cells || hazards.size() > 31U) {
    throw std::invalid_argument("history hazard count exceeds configured exact-search limit");
  }
  if (safe_indices.empty()) {
    throw std::invalid_argument("at least one safe cell is required");
  }
  for (const auto safe : safe_indices) {
    if (safe >= costs.size()) {throw std::out_of_range("safe cell is outside the grid");}
  }
  std::unordered_set<std::uint64_t> triggers;
  std::unordered_map<std::size_t, double> closure_probabilities;
  std::map<std::vector<std::size_t>, double> event_probabilities;
  for (const auto & hazard : hazards) {
    if (hazard.source_index >= costs.size() || hazard.target_index >= costs.size() ||
      hazard.closure_index >= costs.size())
    {
      throw std::out_of_range("history hazard index is outside the grid");
    }
    const auto footprint = closureCells(hazard);
    if (std::adjacent_find(footprint.begin(), footprint.end()) != footprint.end()) {
      throw std::invalid_argument("duplicate cell in one closure footprint");
    }
    for (const auto cell : footprint) {
      if (cell >= costs.size()) {
        throw std::out_of_range("history hazard closure footprint is outside the grid");
      }
    }
    for (const auto & edge : triggerEdges(hazard)) {
      if (edge.first >= costs.size() || edge.second >= costs.size()) {
        throw std::out_of_range("history hazard trigger edge is outside the grid");
      }
      if (manhattan(edge.first, edge.second, width) != 1U) {
        throw std::invalid_argument("history hazard trigger must be a 4-connected edge");
      }
      const auto trigger_key =
        (static_cast<std::uint64_t>(edge.first) << 32U) |
        static_cast<std::uint64_t>(edge.second);
      if (!triggers.insert(trigger_key).second) {
        throw std::invalid_argument("duplicate history hazard trigger edge");
      }
    }
    if (!std::isfinite(hazard.closure_probability) || hazard.closure_probability < 0.0 ||
      hazard.closure_probability > 1.0)
    {
      throw std::invalid_argument("closure probability must be in [0, 1]");
    }
    const auto existing = event_probabilities.find(footprint);
    if (existing != event_probabilities.end() &&
      std::abs(existing->second - hazard.closure_probability) > kEpsilon)
    {
      throw std::invalid_argument("multiple triggers for one closure footprint must share one probability");
    }
    event_probabilities[footprint] = hazard.closure_probability;
    if (!config.joint_outcomes.empty()) {
      if (footprint.size() != 1U) {
        throw std::invalid_argument("cell-keyed explicit joint law requires singleton closure footprints");
      }
      closure_probabilities[footprint.front()] = hazard.closure_probability;
    }
  }
  if (config.robust_pairwise_dependence && hazards.size() == 2U) {
    const double p0 = hazards[0].closure_probability;
    const double p1 = hazards[1].closure_probability;
    const bool shared = closureCells(hazards[0]) == closureCells(hazards[1]);
    const double lower = shared ? p0 : std::max(0.0, p0 + p1 - 1.0);
    const double upper = shared ? p0 : std::min(p0, p1);
    if (std::max(lower, config.pairwise_joint_lower) >
      std::min(upper, config.pairwise_joint_upper) + kEpsilon)
    {
      throw std::invalid_argument("pairwise joint bounds are infeasible for configured events");
    }
  }
  if (!config.joint_outcomes.empty()) {
    // Validate the full latent law before projecting onto activated cells.
    std::set<std::vector<std::size_t>> seen;
    std::unordered_map<std::size_t, double> marginals;
    double mass = 0.0;
    for (const auto & outcome : config.joint_outcomes) {
      if (!std::isfinite(outcome.probability) || outcome.probability < 0.0) {
        throw std::invalid_argument("joint masses must be finite and nonnegative");
      }
      auto cells = outcome.closed_indices;
      std::sort(cells.begin(), cells.end());
      if (std::adjacent_find(cells.begin(), cells.end()) != cells.end() ||
        !seen.insert(cells).second)
      {
        throw std::invalid_argument("duplicate cell or joint realization");
      }
      mass += outcome.probability;
      for (const auto cell : cells) {
        if (closure_probabilities.count(cell) == 0U) {
          throw std::invalid_argument("joint realization contains undeclared closure cell");
        }
        marginals[cell] += outcome.probability;
      }
    }
    if (!std::isfinite(mass) || std::abs(mass - 1.0) > kEpsilon) {
      throw std::invalid_argument("joint masses must sum to one");
    }
    for (const auto & entry : closure_probabilities) {
      if (std::abs(marginals[entry.first] - entry.second) > kEpsilon) {
        throw std::invalid_argument("joint marginal disagrees with declared closure probability");
      }
    }
  }
}

double exactHistoryReturnProbability(
  const std::size_t width,
  const std::size_t height,
  const std::vector<std::uint8_t> & costs,
  const std::size_t current_index,
  const std::vector<std::size_t> & safe_indices,
  const std::vector<HistoryHazard> & hazards,
  const std::uint64_t active_mask,
  const HistorySearchConfig & config)
{
  validateHistorySearchInputs(width, height, costs, safe_indices, hazards, config);
  if (current_index >= costs.size()) {throw std::out_of_range("current cell is outside the grid");}
  if (active_mask >> hazards.size()) {
    throw std::invalid_argument("active hazard mask references an unknown hazard");
  }

  const std::unordered_set<std::size_t> safe(safe_indices.begin(), safe_indices.end());
  return returnProbabilityWith(
    current_index, hazards, active_mask, config,
    [&](const std::unordered_set<std::size_t> & closed) {
      return reachesSafe(width, height, costs, current_index, safe, closed, config);
    });
}

double robustPairwiseHistoryReturnProbability(
  const std::size_t width,
  const std::size_t height,
  const std::vector<std::uint8_t> & costs,
  const std::size_t current_index,
  const std::vector<std::size_t> & safe_indices,
  const std::vector<HistoryHazard> & hazards,
  const std::uint64_t active_mask,
  const HistorySearchConfig & config)
{
  validateHistorySearchInputs(width, height, costs, safe_indices, hazards, config);
  if (!config.robust_pairwise_dependence) {
    return exactHistoryReturnProbability(
      width, height, costs, current_index, safe_indices, hazards, active_mask, config);
  }
  if (current_index >= costs.size()) {
    throw std::out_of_range("current cell is outside the grid");
  }
  if (active_mask >> hazards.size()) {
    throw std::invalid_argument("active hazard mask references an unknown hazard");
  }

  std::vector<std::size_t> active_indices;
  for (std::size_t i = 0; i < hazards.size(); ++i) {
    if ((active_mask & (1ULL << i)) != 0U) {
      active_indices.push_back(i);
    }
  }
  if (active_indices.size() <= 1U) {
    return exactHistoryReturnProbability(
      width, height, costs, current_index, safe_indices, hazards, active_mask, config);
  }
  if (active_indices.size() != 2U) {
    throw std::invalid_argument(
            "robust pairwise return probability requires at most two active hazards");
  }

  const auto first_index = active_indices[0];
  const auto second_index = active_indices[1];
  const auto & first = hazards[first_index];
  const auto & second = hazards[second_index];
  if (closureCells(first) == closureCells(second)) {
    return exactHistoryReturnProbability(
      width, height, costs, current_index, safe_indices, hazards, active_mask, config);
  }
  const double p_first = first.closure_probability;
  const double p_second = second.closure_probability;
  const double frechet_lower = std::max(0.0, p_first + p_second - 1.0);
  const double frechet_upper = std::min(p_first, p_second);
  const double q_lower = std::max(frechet_lower, config.pairwise_joint_lower);
  const double q_upper = std::min(frechet_upper, config.pairwise_joint_upper);
  if (q_lower > q_upper + kEpsilon) {
    throw std::invalid_argument("active pairwise ambiguity set is infeasible");
  }

  std::unordered_set<std::size_t> safe(safe_indices.begin(), safe_indices.end());
  const auto connected = [&](const bool first_closed, const bool second_closed) {
      std::unordered_set<std::size_t> closed;
      if (first_closed) {
        addClosedCells(closed, first, current_index);
      }
      if (second_closed) {
        addClosedCells(closed, second, current_index);
      }
      return reachesSafe(width, height, costs, current_index, safe, closed, config) ? 1.0 : 0.0;
    };

  const double f00 = connected(false, false);
  const double f10 = connected(true, false);
  const double f01 = connected(false, true);
  const double f11 = connected(true, true);
  const double interaction = f00 - f10 - f01 + f11;
  const double q = interaction < 0.0 ? q_upper : q_lower;
  const double p00 = 1.0 - p_first - p_second + q;
  const double p10 = p_first - q;
  const double p01 = p_second - q;
  const double p11 = q;
  const double probability = f00 * p00 + f10 * p10 + f01 * p01 + f11 * p11;
  return std::clamp(probability, 0.0, 1.0);
}

HistorySearchResult planHistoryGridPath(
  const std::size_t width,
  const std::size_t height,
  const std::vector<std::uint8_t> & costs,
  const std::size_t start_index,
  const std::size_t goal_index,
  const std::vector<std::size_t> & safe_indices,
  const std::vector<HistoryHazard> & hazards,
  const std::uint64_t initial_active_mask,
  const HistorySearchConfig & config,
  const std::function<bool()> & cancel_checker)
{
  validateHistorySearchInputs(width, height, costs, safe_indices, hazards, config);
  if (start_index >= costs.size() || goal_index >= costs.size()) {
    throw std::out_of_range("start or goal index is outside the grid");
  }
  if (initial_active_mask >> hazards.size()) {
    throw std::invalid_argument("initial active mask references an unknown hazard");
  }

  HistorySearchResult result;
  if (!traversable(costs[start_index], config) || !traversable(costs[goal_index], config)) {
    return result;
  }

  const auto initial_key = key(start_index, initial_active_mask);

  // Preserve the G1 scenario-reachability cache for distinct closure events.
  // Shared footprints and explicit joint laws keep the exact oracle's event
  // quotient and current-cell conditioning, with one flood per closure set
  // instead of one map search per visited state.
  std::set<std::vector<std::size_t>> footprints;
  for (const auto & hazard : hazards) {footprints.insert(closureCells(hazard));}
  const bool use_scenario_cache =
    config.joint_outcomes.empty() && footprints.size() == hazards.size();
  CachedHistoryReturnOracle oracle(width, height, costs, safe_indices, hazards, config);
  SafeReachabilityCache reachability(width, height, costs, safe_indices, config);
  std::unordered_map<std::uint64_t, double> return_probability_cache;
  const auto returnProbability = [&](const std::size_t cell, const std::uint64_t mask) {
      const auto state_key = key(cell, mask);
      const auto cached = return_probability_cache.find(state_key);
      if (cached != return_probability_cache.end()) {return cached->second;}
      const double probability = use_scenario_cache ?
        oracle.robust(cell, mask) :
        (config.robust_pairwise_dependence ?
        robustPairwiseHistoryReturnProbability(width, height, costs, cell, safe_indices, hazards, mask, config) :
        returnProbabilityWith(
          cell, hazards, mask, config,
          [&](const std::unordered_set<std::size_t> & closed) {
            return reachability.reaches(cell, closed);
          }));
      return_probability_cache.emplace(state_key, probability);
      return probability;
    };

  const bool hard_constraint = config.minimum_return_probability >= 0.0;
  if (hard_constraint &&
    returnProbability(start_index, initial_active_mask) < config.minimum_return_probability)
  {
    result.final_active_mask = initial_active_mask;
    return result;
  }

  std::unordered_map<std::uint64_t, double> cost_so_far{{initial_key, 0.0}};
  std::unordered_map<std::uint64_t, std::uint64_t> parent;
  std::priority_queue<QueueEntry, std::vector<QueueEntry>, GreaterPriority> frontier;
  std::size_t order = 0;
  frontier.push({
    config.neutral_cost * static_cast<double>(manhattan(start_index, goal_index, width)),
    0.0,
    initial_key,
    order});

  while (!frontier.empty()) {
    if (cancel_checker && cancel_checker()) {
      result.cancelled = true;
      return result;
    }
    const auto current = frontier.top();
    frontier.pop();
    const auto known = cost_so_far.find(current.state_key);
    if (known == cost_so_far.end() || current.cost > known->second + kEpsilon) {continue;}
    if (config.max_iterations > 0 && result.expanded_nodes >= config.max_iterations) {return result;}
    ++result.expanded_nodes;

    const auto cell = keyIndex(current.state_key);
    const auto mask = keyMask(current.state_key);
    if (cell == goal_index) {
      result.success = true;
      result.total_cost = known->second;
      result.final_active_mask = mask;
      std::vector<std::uint64_t> states{current.state_key};
      auto cursor = current.state_key;
      while (cursor != initial_key) {
        const auto parent_it = parent.find(cursor);
        if (parent_it == parent.end()) {return HistorySearchResult{};}
        cursor = parent_it->second;
        states.push_back(cursor);
      }
      std::reverse(states.begin(), states.end());
      result.minimum_return_probability = 1.0;
      for (const auto state : states) {
        result.path.push_back(keyIndex(state));
        const double r = returnProbability(keyIndex(state), keyMask(state));
        result.minimum_return_probability = std::min(result.minimum_return_probability, r);
      }
      result.final_return_probability = returnProbability(goal_index, mask);
      return result;
    }

    // Inserting successors may rehash cost_so_far; copy the cost before insertion.
    const double current_cost = known->second;
    for (const auto next : neighbours4(cell, width, height)) {
      if (!traversable(costs[next], config)) {continue;}
      const auto next_mask = activatedAfter(cell, next, hazards, mask);
      const double return_probability = returnProbability(next, next_mask);
      if (hard_constraint && return_probability < config.minimum_return_probability) {continue;}
      const double transition_cost = config.neutral_cost +
        (hard_constraint ? 0.0 : config.recoverability_weight * (1.0 - return_probability));
      const double candidate = current_cost + transition_cost;
      const auto next_key = key(next, next_mask);
      const auto next_known = cost_so_far.find(next_key);
      if (next_known == cost_so_far.end() || candidate + kEpsilon < next_known->second) {
        cost_so_far[next_key] = candidate;
        parent[next_key] = current.state_key;
        ++order;
        frontier.push({
          candidate + config.neutral_cost * static_cast<double>(manhattan(next, goal_index, width)),
          candidate,
          next_key,
          order});
      }
    }
  }
  return result;
}

}  // namespace dynnav_nav2_cpp
