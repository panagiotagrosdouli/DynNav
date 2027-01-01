#include <chrono>
#include <memory>
#include <string>
#include <thread>
#include <vector>

#include "gtest/gtest.h"
#include "nav2_core/global_planner.hpp"
#include "nav2_costmap_2d/costmap_2d_ros.hpp"
#include "pluginlib/class_loader.hpp"
#include "rclcpp/rclcpp.hpp"
#include "rclcpp_lifecycle/lifecycle_node.hpp"

TEST(DynNavPlugin, IsDiscoverableAndInstantiable)
{
  pluginlib::ClassLoader<nav2_core::GlobalPlanner> loader(
    "nav2_core", "nav2_core::GlobalPlanner");
  const auto planner = loader.createSharedInstance("dynnav_nav2_cpp::DynNavGlobalPlanner");
  ASSERT_NE(planner, nullptr);
}

TEST(DynNavPlugin, C01IsDiscoverableAndInstantiable)
{
  pluginlib::ClassLoader<nav2_core::GlobalPlanner> loader("nav2_core", "nav2_core::GlobalPlanner");
  ASSERT_NE(loader.createSharedInstance("dynnav_nav2_cpp::C01ErgoPlanner"), nullptr);
}

TEST(DynNavPlugin, DoorAwarePlannerIsDiscoverableAndInstantiable)
{
  pluginlib::ClassLoader<nav2_core::GlobalPlanner> loader("nav2_core", "nav2_core::GlobalPlanner");
  ASSERT_NE(loader.createSharedInstance("dynnav_nav2_cpp::DoorAwarePlanner"), nullptr);
}

// The map reaches the costmap a moment after the planner is configured.
TEST(DynNavPlugin, HistoryModelWaitsForTheMap)
{
  rclcpp::init(0, nullptr);
  auto costmap = std::make_shared<nav2_costmap_2d::Costmap2DROS>("late_map_costmap");
  costmap->set_parameter(rclcpp::Parameter("plugins", std::vector<std::string>{}));
  costmap->configure();
  auto node = std::make_shared<rclcpp_lifecycle::LifecycleNode>("late_map_planner");
  node->declare_parameter("History.history_aware", true);
  node->declare_parameter("History.history_safe_cells", std::string("250:250"));
  node->declare_parameter("History.history_hazards", std::string("250:250>251:250@260:250@0.5"));

  pluginlib::ClassLoader<nav2_core::GlobalPlanner> loader("nav2_core", "nav2_core::GlobalPlanner");
  const auto planner = loader.createSharedInstance("dynnav_nav2_cpp::DynNavGlobalPlanner");
  ASSERT_LT(costmap->getCostmap()->getSizeInCellsX(), 250U);
  std::thread map([&costmap]() {
      std::this_thread::sleep_for(std::chrono::milliseconds(300));
      costmap->getLayeredCostmap()->resizeMap(300, 300, 0.05, 0.0, 0.0, true);
    });
  EXPECT_NO_THROW(planner->configure(node, "History", nullptr, costmap));
  map.join();
  planner->cleanup();

  // A cell outside the real map is still refused.
  node->declare_parameter("Wrong.history_aware", true);
  node->declare_parameter("Wrong.history_safe_cells", std::string("400:10"));
  node->declare_parameter("Wrong.history_hazards", std::string("250:250>251:250@260:250@0.5"));
  const auto wrong = loader.createSharedInstance("dynnav_nav2_cpp::DynNavGlobalPlanner");
  EXPECT_THROW(wrong->configure(node, "Wrong", nullptr, costmap), std::exception);
  costmap->cleanup();
  rclcpp::shutdown();
}
