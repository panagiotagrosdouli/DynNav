#ifndef DYNNAV_NAV2_CPP__DOOR_GRAPH_HPP_
#define DYNNAV_NAV2_CPP__DOOR_GRAPH_HPP_

#include <cstddef>
#include <cstdint>
#include <functional>
#include <limits>
#include <string>
#include <utility>
#include <vector>

// Planning through doors that may shut behind the robot. No ROS dependency.
//
// The free cells minus the door lines form regions, and doors connect regions.
// Using a door may later shut its target door with a known probability. A plan
// minimises  travel cost + reliability_weight * -log(P(way back is open)).
// See paper/hazard_interaction: a planner that prices each door on its own is a
// lower bound, and is optimal when no doors can cut the way back only together.
namespace dynnav_nav2_cpp::doors
{

using Cell = std::pair<int, int>;

struct Door
{
  std::string name;
  std::vector<Cell> line;      // every cell of the doorway, wall to wall
  int closes{-1};              // index of the door that may shut, or -1
  double probability{0.0};     // in [0, 1)
};

struct Grid
{
  int width{0};
  int height{0};
  std::vector<std::uint8_t> cost;
};

struct Costs
{
  std::uint8_t lethal_threshold{253};
  bool allow_unknown{false};
  double risk_weight{1.0};     // extra cost per cell at the highest non-lethal cost
};

enum class Mode {Shortest, Memoryless, History};

struct Plan
{
  bool success{false};
  bool cancelled{false};
  bool certified{false};       // proved optimal without searching history
  std::vector<Cell> path;
  std::vector<int> doors;      // doors in the order of use
  std::vector<int> shut;       // doors that the map shows as blocked
  double travel_cost{0.0};
  double return_probability{0.0};  // with the doors used before and in this plan
  double current_return_probability{0.0};  // from the start, before moving on
  double objective{0.0};
  double lower_bound{0.0};     // no plan can cost less
  std::size_t expanded{0};
};

void validate(const Grid & grid, const std::vector<Door> & doors);

// Cells of a straight doorway, connected so that no diagonal step slips through.
std::vector<Cell> doorLine(Cell from, Cell to);

// Probability that `from` keeps an open way to `safe` once the doors that the
// used doors act on have been drawn. Blocked doors on the grid count as shut.
double returnProbability(
  const Grid & grid, const std::vector<Door> & doors, Cell from, Cell safe,
  std::uint64_t used, const Costs & costs);

Plan plan(
  const Grid & grid, const std::vector<Door> & doors, Cell start, Cell goal, Cell safe,
  std::uint64_t used, double reliability_weight, Mode mode, const Costs & costs,
  const std::function<bool()> & cancel = [] {return false;});

}  // namespace dynnav_nav2_cpp::doors

#endif  // DYNNAV_NAV2_CPP__DOOR_GRAPH_HPP_
