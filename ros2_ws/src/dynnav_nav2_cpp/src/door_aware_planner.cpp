// Nav2 global planner for buildings where using a door may shut one later.
#include <algorithm>
#include <cmath>
#include <cstdio>
#include <memory>
#include <mutex>
#include <string>
#include <utility>
#include <vector>

#include "dynnav_nav2_cpp/door_graph.hpp"
#include "nav2_core/global_planner.hpp"
#include "nav2_core/planner_exceptions.hpp"
#include "nav2_costmap_2d/costmap_2d_ros.hpp"
#include "nav2_util/node_utils.hpp"
#include "pluginlib/class_list_macros.hpp"
#include "rclcpp/rclcpp.hpp"
#include "std_msgs/msg/empty.hpp"
#include "std_msgs/msg/string.hpp"
#include "tf2_ros/buffer.h"

namespace dynnav_nav2_cpp
{

class DoorAwarePlanner final : public nav2_core::GlobalPlanner
{
public:
  void configure(
    const rclcpp_lifecycle::LifecycleNode::WeakPtr & parent, std::string name,
    std::shared_ptr<tf2_ros::Buffer>, std::shared_ptr<nav2_costmap_2d::Costmap2DROS> costmap) override
  {
    const auto node = parent.lock();
    if (!node || !costmap) {throw nav2_core::PlannerException("door planner: no node or costmap");}
    node_ = parent;
    name_ = std::move(name);
    costmap_ = std::move(costmap);
    logger_ = node->get_logger();
    const auto get = [&](const std::string & key, auto fallback) {
        nav2_util::declare_parameter_if_not_declared(node, name_ + "." + key, rclcpp::ParameterValue(fallback));
        decltype(fallback) value = fallback;
        node->get_parameter(name_ + "." + key, value);
        return value;
      };
    const auto mode = get("mode", std::string("history"));
    if (mode == "history") {mode_ = doors::Mode::History;} else if (mode == "memoryless") {
      mode_ = doors::Mode::Memoryless;
    } else if (mode == "shortest") {mode_ = doors::Mode::Shortest;} else {
      throw nav2_core::PlannerException("door planner: mode must be history, memoryless or shortest");
    }
    weight_m_ = get("reliability_weight_m", 10.0);
    costs_.risk_weight = get("risk_weight", 5.0);
    costs_.allow_unknown = get("allow_unknown", false);
    extend_m_ = get("extend_to_wall_m", 0.3);
    escape_m_ = get("escape_radius_m", 0.4);
    if (!std::isfinite(weight_m_) || weight_m_ < 0.0 || !std::isfinite(costs_.risk_weight) ||
      costs_.risk_weight < 0.0 || !std::isfinite(extend_m_) || extend_m_ < 0.0 ||
      !std::isfinite(escape_m_) || escape_m_ < 0.0)
    {
      throw nav2_core::PlannerException("door planner: weights must be finite and non-negative");
    }
    const auto point = [&](const std::string & key) {
        const auto value = get(key, std::vector<double>{});
        if (value.size() != 2U || !std::isfinite(value[0]) || !std::isfinite(value[1])) {
          throw nav2_core::PlannerException("door planner: " + key + " must be [x, y] in metres");
        }
        return Point{value[0], value[1]};
      };
    safe_ = point("safe_point");
    const auto names = get("doors", std::vector<std::string>{});
    if (names.empty() || names.size() > 64U) {
      throw nav2_core::PlannerException("door planner: list 1 to 64 doors");
    }
    places_.clear();
    for (const auto & door : names) {
      Place place;
      place.name = door;
      place.from = point(door + ".from");
      place.to = point(door + ".to");
      place.probability = get(door + ".probability", 0.0);
      const auto closes = get(door + ".closes", std::string(""));
      const auto found = std::find(names.begin(), names.end(), closes);
      if (!closes.empty() && found == names.end()) {
        throw nav2_core::PlannerException("door planner: " + door + " closes unknown door " + closes);
      }
      place.closes = closes.empty() ? -1 : static_cast<int>(found - names.begin());
      if (!(place.probability >= 0.0 && place.probability < 1.0)) {
        throw nav2_core::PlannerException("door planner: " + door + ".probability must be in [0, 1)");
      }
      places_.push_back(place);
    }
    report_ = node->create_publisher<std_msgs::msg::String>(
      "~/" + name_ + "/report", rclcpp::QoS(1).transient_local());
    reset_ = node->create_subscription<std_msgs::msg::Empty>(
      "~/" + name_ + "/reset_doors", rclcpp::QoS(1), [this](std_msgs::msg::Empty::ConstSharedPtr) {
        const std::lock_guard<std::mutex> lock(mutex_);
        used_ = 0U;
        has_last_ = false;
        RCLCPP_INFO(logger_, "%s: forgot which doors were used", name_.c_str());
      });
    timer_ = node->create_wall_timer(std::chrono::milliseconds(100), [this] {track();});
    RCLCPP_INFO(logger_, "%s: door planner with %zu doors, mode %s", name_.c_str(), places_.size(), mode.c_str());
  }

  void activate() override
  {
    report_->on_activate();
  }
  void deactivate() override {report_->on_deactivate();}
  void cleanup() override
  {
    timer_.reset();
    reset_.reset();
    report_.reset();
    costmap_.reset();
  }

  nav_msgs::msg::Path createPlan(
    const geometry_msgs::msg::PoseStamped & start, const geometry_msgs::msg::PoseStamped & goal,
    std::function<bool()> cancel) override
  {
    if (!costmap_) {throw nav2_core::PlannerException("door planner is not configured");}
    const auto frame = costmap_->getGlobalFrameID();
    if (start.header.frame_id != frame || goal.header.frame_id != frame) {
      throw nav2_core::PlannerTFError("start and goal must be in frame " + frame);
    }
    auto * map = costmap_->getCostmap();
    doors::Grid grid;
    doors::Cell from, to, safe;
    std::vector<std::pair<doors::Cell, doors::Cell>> ends;
    double resolution = 0.0;
    Point origin;
    {
      const std::unique_lock<nav2_costmap_2d::Costmap2D::mutex_t> lock(*map->getMutex());
      grid.width = static_cast<int>(map->getSizeInCellsX());
      grid.height = static_cast<int>(map->getSizeInCellsY());
      resolution = map->getResolution();
      origin = {map->getOriginX(), map->getOriginY()};
      grid.cost.assign(map->getCharMap(), map->getCharMap() + static_cast<std::size_t>(grid.width) * grid.height);
      const auto cell = [&](const Point & p, doors::Cell & out) {
          unsigned int x = 0, y = 0;
          if (!map->worldToMap(p.x, p.y, x, y)) {return false;}
          out = {static_cast<int>(x), static_cast<int>(y)};
          return true;
        };
      if (!cell({start.pose.position.x, start.pose.position.y}, from)) {
        throw nav2_core::StartOutsideMapBounds("start is outside the costmap");
      }
      if (!cell({goal.pose.position.x, goal.pose.position.y}, to)) {
        throw nav2_core::GoalOutsideMapBounds("goal is outside the costmap");
      }
      if (!cell(safe_, safe)) {throw nav2_core::PlannerException("safe_point is outside the costmap");}
      for (const auto & place : places_) {
        doors::Cell a, b;
        if (!cell(place.from, a) || !cell(place.to, b)) {
          throw nav2_core::PlannerException("door " + place.name + " is outside the costmap");
        }
        ends.emplace_back(a, b);
      }
    }
    // A robot that drifted into the inscribed zone must be able to plan its way
    // out. Near the start, cells that are too tight but hold no obstacle (253)
    // count as free at the highest price. Obstacle cells (254) stay blocked.
    const int escape = static_cast<int>(escape_m_ / resolution);
    for (int dy = -escape; dy <= escape; ++dy) {
      for (int dx = -escape; dx <= escape; ++dx) {
        const int x = from.first + dx, y = from.second + dy;
        if (dx * dx + dy * dy > escape * escape || x < 0 || y < 0 || x >= grid.width || y >= grid.height) {
          continue;
        }
        auto & value = grid.cost[static_cast<std::size_t>(y) * grid.width + x];
        if (value == 253) {value = 252;}
      }
    }
    grid.cost[static_cast<std::size_t>(from.second) * grid.width + from.first] = 0;
    const auto open = [&](const doors::Cell & c) {
        if (c.first < 0 || c.second < 0 || c.first >= grid.width || c.second >= grid.height) {return false;}
        const auto value = grid.cost[static_cast<std::size_t>(c.second) * grid.width + c.first];
        return value == 255 ? costs_.allow_unknown : value < costs_.lethal_threshold;
      };
    if (!open(to)) {throw nav2_core::GoalOccupied("goal cell is not free");}

    std::vector<doors::Door> model;
    std::vector<bool> taken(grid.cost.size(), false);
    for (std::size_t i = 0; i < places_.size(); ++i) {
      auto line = doors::doorLine(ends[i].first, ends[i].second);
      grow(line, open, resolution, ends[i]);
      doors::Door door;
      door.name = places_[i].name;
      door.closes = places_[i].closes;
      door.probability = places_[i].probability;
      for (const auto & c : line) {
        const auto at = static_cast<std::size_t>(c.second) * grid.width + c.first;
        if (!taken[at]) {taken[at] = true; door.line.push_back(c);}
      }
      model.push_back(std::move(door));
    }
    track();
    std::uint64_t used = 0U;
    {
      const std::lock_guard<std::mutex> lock(mutex_);
      used = used_;
    }
    doors::Plan result;
    try {
      result = doors::plan(
        grid, model, from, to, safe, used, weight_m_ / resolution, mode_, costs_,
        cancel ? cancel : [] {return false;});
    } catch (const std::exception & error) {
      throw nav2_core::PlannerException(std::string("door planner: ") + error.what());
    }
    if (result.cancelled) {throw nav2_core::PlannerCancelled("door planner was cancelled");}
    if (!result.success) {
      std::string shut;
      for (const int door : result.shut) {shut += " " + places_[door].name;}
      throw nav2_core::NoValidPathCouldBeFound(
              "no open way to the goal; doors shut on the map:" + (shut.empty() ? " none" : shut));
    }
    publish(result, used, resolution);

    nav_msgs::msg::Path path;
    path.header.frame_id = frame;
    path.header.stamp = costmap_->now();
    for (const auto & c : result.path) {
      geometry_msgs::msg::PoseStamped pose;
      pose.header = path.header;
      pose.pose.position.x = origin.x + (c.first + 0.5) * resolution;
      pose.pose.position.y = origin.y + (c.second + 0.5) * resolution;
      path.poses.push_back(pose);
    }
    path.poses.front().pose.position = start.pose.position;
    if (path.poses.size() == 1U) {path.poses.push_back(path.poses.front());}
    path.poses.back().pose = goal.pose;
    for (std::size_t k = 0; k + 1 < path.poses.size(); ++k) {
      const auto & a = path.poses[k].pose.position;
      const auto & b = path.poses[k + 1].pose.position;
      const double yaw = std::atan2(b.y - a.y, b.x - a.x);
      path.poses[k].pose.orientation.z = std::sin(yaw / 2.0);
      path.poses[k].pose.orientation.w = std::cos(yaw / 2.0);
    }
    return path;
  }

private:
  struct Point {double x{0.0}; double y{0.0};};
  struct Place {std::string name; Point from, to; int closes{-1}; double probability{0.0};};

  // Lengthen both ends until they meet a wall, so that the line really divides.
  template<typename Open>
  void grow(
    std::vector<doors::Cell> & line, const Open & open, double resolution,
    const std::pair<doors::Cell, doors::Cell> & ends) const
  {
    const double dx = ends.second.first - ends.first.first, dy = ends.second.second - ends.first.second;
    const double length = std::hypot(dx, dy);
    if (length <= 0.0) {return;}
    const double steps = extend_m_ / resolution;
    for (const double sign : {-1.0, 1.0}) {
      const doors::Cell base = sign < 0.0 ? ends.first : ends.second;
      const doors::Cell tip{
        base.first + static_cast<int>(std::lround(sign * dx / length * steps)),
        base.second + static_cast<int>(std::lround(sign * dy / length * steps))};
      std::vector<doors::Cell> extra;
      for (const auto & c : doors::doorLine(base, tip)) {
        if (c == base) {continue;}
        if (!open(c)) {break;}
        extra.push_back(c);
      }
      if (sign < 0.0) {line.insert(line.begin(), extra.rbegin(), extra.rend());} else {
        line.insert(line.end(), extra.begin(), extra.end());
      }
    }
  }

  // A door counts as used when the robot's centre crosses its line.
  void track()
  {
    const std::lock_guard<std::mutex> lock(mutex_);
    geometry_msgs::msg::PoseStamped pose;
    if (!costmap_ || !costmap_->getRobotPose(pose)) {return;}
    const Point now{pose.pose.position.x, pose.pose.position.y};
    if (has_last_) {
      const auto side = [](const Point & a, const Point & b, const Point & c) {
          return (b.x - a.x) * (c.y - a.y) - (b.y - a.y) * (c.x - a.x);
        };
      for (std::size_t i = 0; i < places_.size(); ++i) {
        const auto & d = places_[i];
        // The half-open test counts a pose exactly on the line once.
        if ((side(d.from, d.to, last_) > 0.0) != (side(d.from, d.to, now) > 0.0) &&
          (side(last_, now, d.from) > 0.0) != (side(last_, now, d.to) > 0.0) && !(used_ >> i & 1U))
        {
          used_ |= 1ULL << i;
          RCLCPP_INFO(logger_, "%s: went through door %s", name_.c_str(), d.name.c_str());
        }
      }
    }
    last_ = now;
    has_last_ = true;
  }

  void publish(const doors::Plan & plan, std::uint64_t used, double resolution)
  {
    const auto list = [&](const std::vector<int> & which) {
        std::string text = "[";
        for (std::size_t k = 0; k < which.size(); ++k) {
          text += (k ? ",\"" : "\"") + places_[which[k]].name + "\"";
        }
        return text + "]";
      };
    std::vector<int> before;
    for (std::size_t i = 0; i < places_.size(); ++i) {
      if (used >> i & 1U) {before.push_back(static_cast<int>(i));}
    }
    char numbers[256];
    std::snprintf(
      numbers, sizeof(numbers),
      "\"return_probability\":%.6f,\"return_probability_now\":%.6f,\"travel_cost_m\":%.3f,"
      "\"regret_bound_m\":%.3f",
      plan.return_probability, plan.current_return_probability, plan.travel_cost * resolution,
      mode_ == doors::Mode::History ? 0.0 :
      std::isfinite(plan.objective) ? std::max(0.0, plan.objective - plan.lower_bound) * resolution : -1.0);
    std_msgs::msg::String message;
    message.data = std::string("{") + numbers + ",\"doors\":" + list(plan.doors) +
      ",\"doors_used_before\":" + list(before) +
      ",\"doors_shut\":" + list(plan.shut) + "}";
    if (report_ && report_->is_activated()) {report_->publish(message);}
    RCLCPP_INFO(logger_, "%s: %s", name_.c_str(), message.data.c_str());
  }

  rclcpp_lifecycle::LifecycleNode::WeakPtr node_;
  std::string name_;
  rclcpp::Logger logger_{rclcpp::get_logger("door_aware_planner")};
  std::shared_ptr<nav2_costmap_2d::Costmap2DROS> costmap_;
  doors::Mode mode_{doors::Mode::History};
  doors::Costs costs_;
  double weight_m_{10.0};
  double extend_m_{0.3};
  double escape_m_{0.4};
  Point safe_;
  std::vector<Place> places_;
  std::mutex mutex_;
  std::uint64_t used_{0U};
  bool has_last_{false};
  Point last_;
  rclcpp_lifecycle::LifecyclePublisher<std_msgs::msg::String>::SharedPtr report_;
  rclcpp::Subscription<std_msgs::msg::Empty>::SharedPtr reset_;
  rclcpp::TimerBase::SharedPtr timer_;
};

}  // namespace dynnav_nav2_cpp

PLUGINLIB_EXPORT_CLASS(dynnav_nav2_cpp::DoorAwarePlanner, nav2_core::GlobalPlanner)
