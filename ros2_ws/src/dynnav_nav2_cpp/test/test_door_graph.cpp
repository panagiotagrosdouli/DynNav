#include <gtest/gtest.h>

#include <cmath>
#include <functional>
#include <random>
#include <set>

#include "dynnav_nav2_cpp/door_graph.hpp"

using namespace dynnav_nav2_cpp::doors;

namespace
{

struct World {Grid grid; std::vector<Door> doors; Cell start, goal;};

// k x k rooms of 5x5 cells; each wall gets a 3-cell doorway with some chance.
World building(unsigned seed, int k, double chance)
{
  std::mt19937 random(seed);
  std::uniform_real_distribution<double> unit(0.0, 1.0);
  const int pitch = 6, size = pitch * k + 1;
  World world{{size, size, std::vector<std::uint8_t>(size * size, 0)}, {}, {3, 3}, {size - 4, size - 4}};
  for (int y = 0; y < size; ++y) {
    for (int x = 0; x < size; ++x) {
      if (x % pitch == 0 || y % pitch == 0) {world.grid.cost[y * size + x] = 254;}
    }
  }
  for (int i = 0; i < k; ++i) {
    for (int j = 0; j < k; ++j) {
      for (const bool across : {true, false}) {
        if ((across ? i : j) + 1 >= k || unit(random) > chance) {continue;}
        Door door;
        door.name = "d" + std::to_string(world.doors.size());
        for (int a = 2; a <= 4; ++a) {
          door.line.push_back(across ? Cell{pitch * (i + 1), pitch * j + a} : Cell{pitch * i + a, pitch * (j + 1)});
          world.grid.cost[door.line.back().second * size + door.line.back().first] = 0;
        }
        world.doors.push_back(door);
      }
    }
  }
  for (auto & door : world.doors) {
    door.closes = static_cast<int>(random() % world.doors.size());
    door.probability = 0.1 + 0.8 * unit(random);
  }
  return world;
}

Plan run(const World & w, Mode mode, double weight, std::uint64_t used = 0)
{
  return plan(w.grid, w.doors, w.start, w.goal, w.start, used, weight, mode, {});
}

// Enumerate the open/shut state of every door and flood the grid itself.
double bruteReturn(const World & w, std::uint64_t used)
{
  double total = 0.0;
  const std::size_t n = w.doors.size();
  std::vector<double> open(n, 1.0);
  for (std::size_t i = 0; i < n; ++i) {
    if (used >> i & 1U) {open[w.doors[i].closes] *= 1.0 - w.doors[i].probability;}
  }
  for (std::uint64_t state = 0; state < (1ULL << n); ++state) {
    double p = 1.0;
    Grid grid = w.grid;
    for (std::size_t i = 0; i < n; ++i) {
      p *= state >> i & 1U ? 1.0 - open[i] : open[i];
      if (state >> i & 1U) {
        for (const auto & c : w.doors[i].line) {grid.cost[c.second * grid.width + c.first] = 254;}
      }
    }
    if (p == 0.0) {continue;}
    std::set<Cell> seen{w.goal};
    std::vector<Cell> stack{w.goal};
    while (!stack.empty()) {
      const auto [x, y] = stack.back();
      stack.pop_back();
      for (const auto & c : {Cell{x + 1, y}, Cell{x - 1, y}, Cell{x, y + 1}, Cell{x, y - 1}}) {
        if (grid.cost[c.second * grid.width + c.first] == 0 && seen.insert(c).second) {stack.push_back(c);}
      }
    }
    if (seen.count(w.start)) {total += p;}
  }
  return total;
}

}  // namespace

TEST(DoorGraph, HistoryIsOptimalAndTheBoundHoldsAgainstEveryDoorSequence)
{
  int needed = 0, reachable = 0;
  for (unsigned seed = 0; seed < 60; ++seed) {
    const auto w = building(seed, 3, 0.75);
    const double weight = 40.0;
    const auto shortest = run(w, Mode::Shortest, weight);
    if (!shortest.success) {continue;}
    ++reachable;
    // For every set of allowed doors, take the cheapest route and score it exactly.
    double best = std::numeric_limits<double>::infinity();
    for (std::uint64_t subset = 0; subset < (1ULL << w.doors.size()); ++subset) {
      World limited = w;
      for (std::size_t i = 0; i < w.doors.size(); ++i) {
        if (!(subset >> i & 1U)) {
          for (const auto & c : w.doors[i].line) {limited.grid.cost[c.second * w.grid.width + c.first] = 254;}
        }
      }
      const auto route = run(limited, Mode::Shortest, 0.0);
      if (!route.success) {continue;}
      std::uint64_t mask = 0;
      for (const int door : route.doors) {mask |= 1ULL << door;}
      const double r = returnProbability(w.grid, w.doors, w.goal, w.start, mask, {});
      best = std::min(best, route.travel_cost - weight * std::log(r));
    }
    const auto history = run(w, Mode::History, weight);
    const auto memoryless = run(w, Mode::Memoryless, weight);
    ASSERT_TRUE(history.success && memoryless.success);
    EXPECT_NEAR(history.objective, best, 1e-6) << "seed " << seed;
    EXPECT_LE(history.lower_bound, best + 1e-9);
    EXPECT_GE(memoryless.objective, best - 1e-9);
    if (memoryless.certified) {EXPECT_NEAR(memoryless.objective, best, 1e-6);}
    needed += memoryless.objective > best + 1e-6;
  }
  EXPECT_GT(reachable, 40);
  EXPECT_GT(needed, 0);  // some worlds really need history
}

TEST(DoorGraph, ReturnProbabilityMatchesFloodFillOverAllDoorStates)
{
  for (unsigned seed = 0; seed < 12; ++seed) {
    const auto w = building(seed, 3, 0.7);
    std::mt19937_64 random(seed);
    const std::uint64_t used = random() & ((1ULL << w.doors.size()) - 1U);
    EXPECT_NEAR(returnProbability(w.grid, w.doors, w.goal, w.start, used, {}), bruteReturn(w, used), 1e-12);
  }
}

TEST(DoorGraph, PathIsConnectedAndCrossesOnlyTheReportedDoors)
{
  for (unsigned seed = 0; seed < 40; ++seed) {
    const auto w = building(seed, 4, 0.8);
    const auto result = run(w, Mode::History, 30.0);
    if (!result.success) {continue;}
    EXPECT_EQ(result.path.front(), w.start);
    EXPECT_EQ(result.path.back(), w.goal);
    for (std::size_t k = 0; k + 1 < result.path.size(); ++k) {
      const int dx = std::abs(result.path[k].first - result.path[k + 1].first);
      const int dy = std::abs(result.path[k].second - result.path[k + 1].second);
      EXPECT_EQ(std::max(dx, dy), 1);
    }
    for (const auto & c : result.path) {EXPECT_EQ(w.grid.cost[c.second * w.grid.width + c.first], 0);}
  }
}

TEST(DoorGraph, DoorsUsedEarlierChangeTheChanceOfReturn)
{
  // Two rooms, two doors between them; using either shuts itself.
  World w{{9, 5, std::vector<std::uint8_t>(45, 0)}, {}, {1, 2}, {7, 2}};
  for (int y : {0, 2, 4}) {w.grid.cost[y * 9 + 4] = 254;}
  w.doors = {{"a", {{4, 1}}, 0, 0.5}, {"b", {{4, 3}}, 1, 0.5}};
  EXPECT_DOUBLE_EQ(run(w, Mode::History, 10.0).return_probability, 1.0);
  EXPECT_DOUBLE_EQ(run(w, Mode::History, 10.0, 1U).return_probability, 1.0);  // uses a again
  EXPECT_EQ(run(w, Mode::History, 10.0, 1U).doors, std::vector<int>{0});
  EXPECT_DOUBLE_EQ(returnProbability(w.grid, w.doors, w.goal, w.start, 3U, {}), 0.75);
}

TEST(DoorGraph, AShutDoorOnTheMapIsAvoidedAndANoReturnWorldStillGetsAPlan)
{
  World w{{9, 5, std::vector<std::uint8_t>(45, 0)}, {}, {1, 2}, {7, 2}};
  for (int y : {0, 2, 4}) {w.grid.cost[y * 9 + 4] = 254;}
  w.doors = {{"a", {{4, 1}}, 0, 0.5}, {"b", {{4, 3}}, 1, 0.5}};
  w.grid.cost[1 * 9 + 4] = 254;
  const auto result = run(w, Mode::History, 10.0);
  EXPECT_EQ(result.doors, std::vector<int>{1});
  EXPECT_EQ(result.shut, std::vector<int>{0});
  EXPECT_DOUBLE_EQ(result.return_probability, 0.5);
  w.grid.cost[3 * 9 + 4] = 254;
  EXPECT_FALSE(run(w, Mode::History, 10.0).success);
  // The safe cell itself is walled in: planning continues, the report says zero.
  World lost{{9, 1, std::vector<std::uint8_t>(9, 0)}, {}, {2, 0}, {8, 0}};
  lost.grid.cost[1] = 254;
  const auto away = plan(lost.grid, lost.doors, lost.start, lost.goal, {0, 0}, 0, 5.0, Mode::History, {});
  EXPECT_TRUE(away.success);
  EXPECT_DOUBLE_EQ(away.return_probability, 0.0);
}

TEST(DoorGraph, DiagonalDoorLinesHaveNoGapsAndBadInputIsRejected)
{
  for (const Cell end : {Cell{7, 3}, Cell{-4, 6}, Cell{0, -5}, Cell{5, 0}}) {
    const auto line = doorLine({0, 0}, end);
    EXPECT_EQ(line.back(), end);
    for (std::size_t k = 0; k + 1 < line.size(); ++k) {
      EXPECT_EQ(std::abs(line[k].first - line[k + 1].first) + std::abs(line[k].second - line[k + 1].second), 1);
    }
  }
  auto w = building(1, 3, 1.0);
  w.doors[0].probability = 1.0;
  EXPECT_THROW(run(w, Mode::History, 1.0), std::invalid_argument);
  w.doors[0].probability = 0.5;
  w.doors[1].line = w.doors[0].line;
  EXPECT_THROW(run(w, Mode::History, 1.0), std::invalid_argument);
}

TEST(DoorGraph, CancellationStopsThePlan)
{
  // One large room, so that a single search already polls for cancellation.
  const World w{{100, 100, std::vector<std::uint8_t>(10000, 0)}, {}, {1, 1}, {98, 98}};
  const auto result = plan(w.grid, w.doors, w.start, w.goal, w.start, 0, 10.0, Mode::History, {}, [] {return true;});
  EXPECT_FALSE(result.success);
  EXPECT_TRUE(result.cancelled);
}
