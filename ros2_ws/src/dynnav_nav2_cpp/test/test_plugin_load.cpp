#include <memory>

#include "gtest/gtest.h"
#include "nav2_core/global_planner.hpp"
#include "pluginlib/class_loader.hpp"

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
