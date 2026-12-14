// Dependency-free cross-language test driver, not a robot executable.
#include "dynnav_nav2_cpp/history_grid_search.hpp"
#include <iomanip>
#include <iostream>
#include <stdexcept>
#include <string>
#include <vector>

using namespace dynnav_nav2_cpp;

int main()
{
  std::cout << std::setprecision(17);
  for (std::size_t width : {5U, 6U}) {
    const std::size_t height = 3;
    std::vector<std::uint8_t> costs(width * height, 0);
    for (std::size_t x = 1; x + 1 < width; ++x) {costs[width + x] = 254;}
    std::vector<std::size_t> safe{0};
    if (width == 6) {safe.push_back(2 * width);}
    const std::size_t goal = 2 * width - 1;
    const std::size_t bottom = 2 * width + 2;
    const std::vector<HistoryHazard> hazards{{1,2,2,.5},{2,3,bottom,.5}};
    for (int law = 0; law < 4; ++law) {
      HistorySearchConfig cfg;
      cfg.allow_unknown = false;
      cfg.recoverability_weight = 8.0;
      if (law == 1) {cfg.joint_outcomes = {{{},.25},{{2},.25},{{bottom},.25},{{2,bottom},.25}};}
      if (law == 2) {cfg.joint_outcomes = {{{},.5},{{2,bottom},.5}};}
      if (law == 3) {cfg.joint_outcomes = {{{2},.5},{{bottom},.5}};}
      for (std::uint64_t mask = 0; mask < 4; ++mask) {
        for (std::size_t cell = 0; cell < costs.size(); ++cell) {
          if (costs[cell] != 0) {continue;}
          const double p = exactHistoryReturnProbability(width,height,costs,cell,safe,hazards,mask,cfg);
          std::cout << "P " << width << " " << law << " " << mask << " " << cell << " " << p << "\n";
        }
      }
      for (double floor : {-1., 0., .5, .75, .9, 1.}) {
        cfg.minimum_return_probability = floor;
        for (const auto start : {0U, 3U, static_cast<unsigned int>(goal)}) {
          for (std::uint64_t mask = 0; mask < 4; ++mask) {
            // Soft search is compared with Python's persistent-history planner.
            const auto r = planHistoryGridPath(width,height,costs,start,goal,safe,hazards,mask,cfg);
            std::cout << "R " << width << " " << law << " " << floor << " " << start << " " << mask
                      << " " << r.success << " " << r.total_cost << " " << r.minimum_return_probability
                      << " " << r.final_return_probability << " " << r.final_active_mask << " " << r.path.size();
            for (const auto cell : r.path) {std::cout << " " << cell;}
            std::cout << "\n";
          }
        }
      }
    }
  }
}
