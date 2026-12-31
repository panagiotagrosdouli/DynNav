#include "dynnav_nav2_cpp/door_graph.hpp"

#include <algorithm>
#include <cmath>
#include <map>
#include <queue>
#include <set>
#include <stdexcept>

namespace dynnav_nav2_cpp::doors
{
namespace
{

constexpr double kInfinity = std::numeric_limits<double>::infinity();
constexpr int kBlocked = -1;
constexpr double kDiagonal = 1.4142135623730951;

struct Cancelled {};

class Map
{
public:
  Map(const Grid & grid, const std::vector<Door> & doors, const Costs & costs)
  : grid_(grid), doors_(doors), costs_(costs),
    line_of_(grid.cost.size(), -1), region_(grid.cost.size(), kBlocked)
  {
    validate(grid, doors);
    for (std::size_t i = 0; i < doors.size(); ++i) {
      for (const auto & cell : doors[i].line) {
        line_of_[index(cell)] = static_cast<int>(i);
      }
    }
    for (std::size_t seed = 0; seed < region_.size(); ++seed) {
      if (region_[seed] != kBlocked || line_of_[seed] >= 0 || !passable(seed)) {continue;}
      std::vector<std::size_t> stack{seed};
      region_[seed] = regions_;
      while (!stack.empty()) {
        const auto cell = stack.back();
        stack.pop_back();
        for (const auto near : neighbours4(cell)) {
          if (region_[near] == kBlocked && line_of_[near] < 0 && passable(near)) {
            region_[near] = regions_;
            stack.push_back(near);
          }
        }
      }
      ++regions_;
    }
    for (const auto & door : doors) {
      std::set<int> sides;
      std::size_t best = grid.cost.size();
      double best_score = kInfinity;
      const double middle = 0.5 * static_cast<double>(door.line.size() - 1);
      for (std::size_t k = 0; k < door.line.size(); ++k) {
        const auto cell = index(door.line[k]);
        if (!passable(cell)) {continue;}
        for (const auto near : neighbours4(cell)) {
          if (region_[near] != kBlocked) {sides.insert(region_[near]);}
        }
        const double score = 1000.0 * weight(cell) + std::abs(static_cast<double>(k) - middle);
        if (score < best_score) {best_score = score; best = cell;}
      }
      centre_.push_back(best);
      sides_.emplace_back(sides.begin(), sides.end());
    }
  }

  std::size_t index(const Cell & cell) const
  {
    return static_cast<std::size_t>(cell.second) * grid_.width + cell.first;
  }
  Cell cell(std::size_t i) const
  {
    return {static_cast<int>(i % grid_.width), static_cast<int>(i / grid_.width)};
  }
  bool passable(std::size_t i) const
  {
    const auto value = grid_.cost[i];
    return value == 255 ? costs_.allow_unknown : value < costs_.lethal_threshold;
  }
  double weight(std::size_t i) const
  {
    const double risk = grid_.cost[i] == 255 ? 0.5 : grid_.cost[i] / 252.0;
    return 1.0 + costs_.risk_weight * risk;
  }
  // A robot inside a doorway touches the regions on both sides.
  std::vector<int> regionsAt(std::size_t i) const
  {
    if (line_of_[i] >= 0) {return sides_[line_of_[i]];}
    return region_[i] == kBlocked ? std::vector<int>{} : std::vector<int>{region_[i]};
  }
  bool shut(std::size_t door) const {return centre_[door] == grid_.cost.size();}
  std::size_t centre(std::size_t door) const {return centre_[door];}
  const std::vector<int> & sides(std::size_t door) const {return sides_[door];}
  int regions() const {return regions_;}

  // Cheapest travel from one cell inside a region and the doorways around it.
  struct Reach {std::vector<double> cost; std::vector<std::int64_t> parent;};
  Reach reach(std::size_t origin, int region, const std::function<bool()> & cancel) const
  {
    Reach out{std::vector<double>(region_.size(), kInfinity),
      std::vector<std::int64_t>(region_.size(), -1)};
    using Entry = std::pair<double, std::size_t>;
    std::priority_queue<Entry, std::vector<Entry>, std::greater<Entry>> open;
    const auto allowed = [&](std::size_t i) {
        return passable(i) && (region_[i] == region || line_of_[i] >= 0);
      };
    out.cost[origin] = 0.0;
    open.emplace(0.0, origin);
    std::size_t count = 0;
    while (!open.empty()) {
      const auto [cost, at] = open.top();
      open.pop();
      if (cost > out.cost[at]) {continue;}
      if ((++count & 1023U) == 0 && cancel()) {throw Cancelled{};}
      const auto [x, y] = cell(at);
      for (int dy = -1; dy <= 1; ++dy) {
        for (int dx = -1; dx <= 1; ++dx) {
          const int nx = x + dx, ny = y + dy;
          if ((dx == 0 && dy == 0) || nx < 0 || ny < 0 || nx >= grid_.width || ny >= grid_.height) {
            continue;
          }
          const auto near = index({nx, ny});
          if (!allowed(near)) {continue;}
          if (dx != 0 && dy != 0 && (!allowed(index({nx, y})) || !allowed(index({x, ny})))) {
            continue;
          }
          const double next = cost + (dx != 0 && dy != 0 ? kDiagonal : 1.0) * weight(near);
          if (next < out.cost[near]) {
            out.cost[near] = next;
            out.parent[near] = static_cast<std::int64_t>(at);
            open.emplace(next, near);
          }
        }
      }
    }
    return out;
  }

  double returnProbability(
    const std::vector<int> & from, const std::vector<int> & to, std::uint64_t used,
    int removed = -1) const
  {
    std::vector<double> open(doors_.size(), 1.0);
    for (std::size_t i = 0; i < doors_.size(); ++i) {
      if (shut(i) || static_cast<int>(i) == removed) {open[i] = 0.0;}
      if ((used >> i & 1U) && doors_[i].closes >= 0) {
        open[doors_[i].closes] *= 1.0 - doors_[i].probability;
      }
    }
    std::size_t budget = 1U << 22;
    return factor(open, from, to, budget);
  }

private:
  std::vector<std::size_t> neighbours4(std::size_t i) const
  {
    const auto [x, y] = cell(i);
    std::vector<std::size_t> out;
    if (x > 0) {out.push_back(i - 1);}
    if (x + 1 < grid_.width) {out.push_back(i + 1);}
    if (y > 0) {out.push_back(i - grid_.width);}
    if (y + 1 < grid_.height) {out.push_back(i + grid_.width);}
    return out;
  }

  std::vector<bool> spread(
    const std::vector<double> & open, const std::vector<int> & from, bool certain) const
  {
    std::vector<bool> seen(regions_, false);
    for (const int region : from) {seen[region] = true;}
    for (bool grew = true; grew; ) {
      grew = false;
      for (std::size_t i = 0; i < doors_.size(); ++i) {
        if (certain ? open[i] < 1.0 : open[i] <= 0.0) {continue;}
        const auto & side = sides_[i];
        if (std::none_of(side.begin(), side.end(), [&](int r) {return seen[r];})) {continue;}
        for (const int region : side) {
          if (!seen[region]) {seen[region] = grew = true;}
        }
      }
    }
    return seen;
  }

  double factor(
    std::vector<double> & open, const std::vector<int> & from, const std::vector<int> & to,
    std::size_t & budget) const
  {
    if (budget-- == 0) {throw std::runtime_error("too many uncertain doors for an exact answer");}
    const auto reaches = [&](const std::vector<bool> & seen) {
        return std::any_of(to.begin(), to.end(), [&](int r) {return seen[r];});
      };
    const auto sure = spread(open, from, true);
    if (reaches(sure)) {return 1.0;}
    if (!reaches(spread(open, from, false))) {return 0.0;}
    for (std::size_t i = 0; i < doors_.size(); ++i) {
      if (open[i] <= 0.0 || open[i] >= 1.0 ||
        std::none_of(sides_[i].begin(), sides_[i].end(), [&](int r) {return sure[r];})) {continue;}
      const double p = open[i];
      open[i] = 1.0;
      const double yes = factor(open, from, to, budget);
      open[i] = 0.0;
      const double no = factor(open, from, to, budget);
      open[i] = p;
      return p * yes + (1.0 - p) * no;
    }
    return 0.0;
  }

  const Grid & grid_;
  const std::vector<Door> & doors_;
  const Costs costs_;
  std::vector<int> line_of_;
  std::vector<int> region_;
  int regions_{0};
  std::vector<std::size_t> centre_;
  std::vector<std::vector<int>> sides_;
};

struct Edge {int to; double cost; int region;};

struct Graph
{
  // Node 0 is the start and node 1 the goal; the others are (door, region entered).
  std::vector<std::pair<int, int>> nodes{{-1, -1}, {-1, -1}};
  std::vector<std::vector<Edge>> edges;
};

double loss(double probability)
{
  return probability > 0.0 ? std::max(0.0, -std::log(probability)) : kInfinity;
}

// Cheapest cost to the goal when entering a node costs its door's price.
std::vector<double> costToGo(const Graph & graph, const std::vector<double> & price)
{
  std::vector<std::vector<Edge>> back(graph.nodes.size());
  for (std::size_t from = 0; from < graph.nodes.size(); ++from) {
    for (const auto & edge : graph.edges[from]) {
      const int door = graph.nodes[edge.to].first;
      back[edge.to].push_back({static_cast<int>(from), edge.cost + (door < 0 ? 0.0 : price[door]), 0});
    }
  }
  std::vector<double> cost(graph.nodes.size(), kInfinity);
  using Entry = std::pair<double, int>;
  std::priority_queue<Entry, std::vector<Entry>, std::greater<Entry>> open;
  cost[1] = 0.0;
  open.emplace(0.0, 1);
  while (!open.empty()) {
    const auto [value, at] = open.top();
    open.pop();
    if (value > cost[at]) {continue;}
    for (const auto & edge : back[at]) {
      if (value + edge.cost < cost[edge.to]) {
        cost[edge.to] = value + edge.cost;
        open.emplace(cost[edge.to], edge.to);
      }
    }
  }
  return cost;
}

std::vector<int> follow(
  const Graph & graph, const std::vector<double> & price, const std::vector<double> & cost)
{
  std::vector<int> route{0};
  while (route.back() != 1) {
    double best = kInfinity;
    int next = 1;
    for (const auto & edge : graph.edges[route.back()]) {
      const int door = graph.nodes[edge.to].first;
      const double value = edge.cost + (door < 0 ? 0.0 : price[door]) + cost[edge.to];
      if (value < best) {best = value; next = edge.to;}
    }
    route.push_back(next);
  }
  return route;
}

}  // namespace

void validate(const Grid & grid, const std::vector<Door> & doors)
{
  if (grid.width <= 0 || grid.height <= 0 ||
    grid.cost.size() != static_cast<std::size_t>(grid.width) * grid.height)
  {
    throw std::invalid_argument("grid size does not match its data");
  }
  if (doors.size() > 64U) {throw std::invalid_argument("at most 64 doors are supported");}
  std::set<Cell> seen;
  for (const auto & door : doors) {
    if (door.line.empty()) {throw std::invalid_argument("door " + door.name + " has no cells");}
    if (door.closes < -1 || door.closes >= static_cast<int>(doors.size())) {
      throw std::invalid_argument("door " + door.name + " closes an unknown door");
    }
    if (!(door.probability >= 0.0 && door.probability < 1.0)) {
      throw std::invalid_argument("door " + door.name + " needs a probability in [0, 1)");
    }
    for (const auto & cell : door.line) {
      if (cell.first < 0 || cell.second < 0 || cell.first >= grid.width || cell.second >= grid.height) {
        throw std::invalid_argument("door " + door.name + " lies outside the map");
      }
      if (!seen.insert(cell).second) {
        throw std::invalid_argument("door " + door.name + " overlaps another door");
      }
    }
  }
}

std::vector<Cell> doorLine(Cell from, Cell to)
{
  std::vector<Cell> line{from};
  const int dx = std::abs(to.first - from.first), dy = std::abs(to.second - from.second);
  const int sx = to.first > from.first ? 1 : -1, sy = to.second > from.second ? 1 : -1;
  int ix = 0, iy = 0;
  while (ix < dx || iy < dy) {
    // One axis per step, so neighbouring cells share an edge.
    if ((1 + 2 * ix) * dy < (1 + 2 * iy) * dx || iy == dy) {++ix; from.first += sx;} else {
      ++iy; from.second += sy;
    }
    line.push_back(from);
  }
  return line;
}

double returnProbability(
  const Grid & grid, const std::vector<Door> & doors, Cell from, Cell safe,
  std::uint64_t used, const Costs & costs)
{
  const Map map(grid, doors, costs);
  return map.returnProbability(
    map.regionsAt(map.index(from)), map.regionsAt(map.index(safe)), used);
}

Plan plan(
  const Grid & grid, const std::vector<Door> & doors, Cell start, Cell goal, Cell safe,
  std::uint64_t used, double reliability_weight, Mode mode, const Costs & costs,
  const std::function<bool()> & cancel)
{
  if (!std::isfinite(reliability_weight) || reliability_weight < 0.0) {
    throw std::invalid_argument("reliability weight must be finite and non-negative");
  }
  const Map map(grid, doors, costs);
  for (const auto & cell : {start, goal, safe}) {
    if (cell.first < 0 || cell.second < 0 || cell.first >= grid.width || cell.second >= grid.height) {
      throw std::invalid_argument("start, goal and safe cell must lie on the map");
    }
  }
  Plan out;
  const auto start_i = map.index(start), goal_i = map.index(goal);
  const auto from = map.regionsAt(start_i), target = map.regionsAt(goal_i);
  const auto home = map.regionsAt(map.index(safe));
  for (std::size_t i = 0; i < doors.size(); ++i) {
    if (map.shut(i)) {out.shut.push_back(static_cast<int>(i));}
  }
  if (from.empty() || target.empty()) {return out;}
  out.current_return_probability = map.returnProbability(from, home, used);

  try {
    // Abstract graph: one Dijkstra per doorway side.
    Graph graph;
    std::map<std::pair<int, int>, int> id;
    for (std::size_t i = 0; i < doors.size(); ++i) {
      if (map.shut(i) || map.sides(i).size() < 2U) {continue;}
      for (const int side : map.sides(i)) {
        id[{static_cast<int>(i), side}] = static_cast<int>(graph.nodes.size());
        graph.nodes.emplace_back(static_cast<int>(i), side);
      }
    }
    graph.edges.resize(graph.nodes.size());
    const auto connect = [&](int node, std::size_t origin, int region) {
        const auto reach = map.reach(origin, region, cancel);
        if (std::find(target.begin(), target.end(), region) != target.end() &&
          std::isfinite(reach.cost[goal_i]))
        {
          graph.edges[node].push_back({1, reach.cost[goal_i], region});
        }
        for (std::size_t j = 0; j < doors.size(); ++j) {
          const auto & sides = map.sides(j);
          if (map.shut(j) || static_cast<int>(j) == graph.nodes[node].first ||
            std::find(sides.begin(), sides.end(), region) == sides.end() ||
            !std::isfinite(reach.cost[map.centre(j)])) {continue;}
          for (const int side : sides) {
            if (side != region) {
              graph.edges[node].push_back(
                {id.at({static_cast<int>(j), side}), reach.cost[map.centre(j)], region});
            }
          }
        }
      };
    for (const int region : from) {connect(0, start_i, region);}
    for (std::size_t node = 2; node < graph.nodes.size(); ++node) {
      connect(static_cast<int>(node), map.centre(graph.nodes[node].first), graph.nodes[node].second);
    }

    const auto final_loss = [&](std::uint64_t mask) {
        return loss(map.returnProbability(target, home, mask));
      };
    const double base = final_loss(used);
    // With no way back at all, reliability cannot guide the choice.
    const double weight = std::isfinite(base) ? reliability_weight : 0.0;
    std::vector<double> none(doors.size(), 0.0), single(doors.size(), 0.0), cautious(doors.size(), 0.0);
    for (std::size_t i = 0; i < doors.size(); ++i) {
      if (doors[i].closes < 0 || (used >> i & 1U)) {continue;}
      cautious[i] = -weight * std::log(1.0 - doors[i].probability);
      // The door it shuts matters on its own if no way back avoids it.
      if (map.returnProbability(target, home, 0U, doors[i].closes) <= 0.0) {single[i] = cautious[i];}
    }

    const auto mask_of = [&](const std::vector<int> & route) {
        std::uint64_t mask = used;
        for (const int node : route) {
          if (graph.nodes[node].first >= 0) {mask |= 1ULL << graph.nodes[node].first;}
        }
        return mask;
      };
    const auto travel = [&](const std::vector<int> & route) {
        double sum = 0.0;
        for (std::size_t k = 0; k + 1 < route.size(); ++k) {
          double best = kInfinity;
          for (const auto & edge : graph.edges[route[k]]) {
            if (edge.to == route[k + 1]) {best = std::min(best, edge.cost);}
          }
          sum += best;
        }
        return sum;
      };
    const auto objective = [&](const std::vector<int> & route) {
        return travel(route) + (weight > 0.0 ? weight * final_loss(mask_of(route)) : 0.0);
      };

    const auto remaining = costToGo(graph, single);
    if (!std::isfinite(remaining[0])) {return out;}
    out.lower_bound = remaining[0] + (weight > 0.0 ? weight * base : 0.0);
    std::vector<int> route;
    if (mode == Mode::Shortest) {
      route = follow(graph, none, costToGo(graph, none));
    } else {
      route = follow(graph, single, remaining);
      const auto other = follow(graph, cautious, costToGo(graph, cautious));
      if (objective(other) < objective(route)) {route = other;}
    }
    out.certified = objective(route) <= out.lower_bound + 1e-9;

    if (mode == Mode::History && !out.certified) {
      struct Label {double travel; std::uint64_t mask; int node; int parent;};
      std::vector<Label> labels{{0.0, used, 0, -1}};
      std::vector<std::vector<int>> at(graph.nodes.size());
      std::map<std::uint64_t, double> losses;
      const auto cached = [&](std::uint64_t mask) {
          const auto found = losses.find(mask);
          return found != losses.end() ? found->second : losses[mask] = final_loss(mask);
        };
      using Entry = std::pair<double, int>;
      std::priority_queue<Entry, std::vector<Entry>, std::greater<Entry>> open;
      open.emplace(out.lower_bound, 0);
      at[0].push_back(0);
      while (!open.empty()) {
        const int current = open.top().second;
        open.pop();
        const Label label = labels[current];
        if (std::find(at[label.node].begin(), at[label.node].end(), current) == at[label.node].end()) {
          continue;
        }
        if ((++out.expanded & 255U) == 0 && cancel()) {throw Cancelled{};}
        if (label.node == 1) {
          route.clear();
          for (int k = current; k >= 0; k = labels[k].parent) {route.push_back(labels[k].node);}
          std::reverse(route.begin(), route.end());
          break;
        }
        for (const auto & edge : graph.edges[label.node]) {
          const int door = graph.nodes[edge.to].first;
          const Label next{label.travel + edge.cost,
            label.mask | (door < 0 ? 0ULL : 1ULL << door), edge.to, current};
          auto & kept = at[edge.to];
          if (std::any_of(kept.begin(), kept.end(), [&](int k) {
              return labels[k].travel <= next.travel && (labels[k].mask & ~next.mask) == 0U;
            })) {continue;}
          const double key = next.travel + weight * cached(next.mask) + remaining[edge.to];
          if (!std::isfinite(key)) {continue;}
          kept.erase(std::remove_if(kept.begin(), kept.end(), [&](int k) {
              return next.travel <= labels[k].travel && (next.mask & ~labels[k].mask) == 0U;
            }), kept.end());
          kept.push_back(static_cast<int>(labels.size()));
          open.emplace(key, static_cast<int>(labels.size()));
          labels.push_back(next);
        }
      }
    }

    // Travel legs, cell by cell.
    std::size_t origin = start_i;
    out.path.push_back(start);
    for (std::size_t k = 0; k + 1 < route.size(); ++k) {
      const Edge * leg = nullptr;
      for (const auto & edge : graph.edges[route[k]]) {
        if (edge.to == route[k + 1] && (!leg || edge.cost < leg->cost)) {leg = &edge;}
      }
      const int door = graph.nodes[leg->to].first;
      const std::size_t end = door < 0 ? goal_i : map.centre(door);
      const auto reach = map.reach(origin, leg->region, cancel);
      std::vector<Cell> cells;
      for (auto at = static_cast<std::int64_t>(end); at != static_cast<std::int64_t>(origin);
        at = reach.parent[at])
      {
        cells.push_back(map.cell(static_cast<std::size_t>(at)));
      }
      out.path.insert(out.path.end(), cells.rbegin(), cells.rend());
      if (door >= 0) {out.doors.push_back(door);}
      origin = end;
    }
    out.travel_cost = travel(route);
    out.return_probability = map.returnProbability(target, home, mask_of(route));
    out.objective = objective(route);
    out.success = true;
  } catch (const Cancelled &) {
    out = Plan{};
    out.cancelled = true;
  }
  return out;
}

}  // namespace dynnav_nav2_cpp::doors
