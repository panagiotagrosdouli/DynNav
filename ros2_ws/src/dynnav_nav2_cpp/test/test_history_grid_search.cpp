#include <gtest/gtest.h>

#include <algorithm>
#include <cstdint>
#include <stdexcept>
#include <vector>

#include "dynnav_nav2_cpp/history_grid_search.hpp"

namespace
{

using dynnav_nav2_cpp::HistoryHazard;
using dynnav_nav2_cpp::HistorySearchConfig;
using dynnav_nav2_cpp::exactHistoryReturnProbability;
using dynnav_nav2_cpp::planHistoryGridPath;


TEST(HistoryGridSearch, NoActiveHazardsStillChecksStaticSafeReachability)
{
  const std::size_t width = 3;
  const std::size_t height = 1;
  const std::vector<std::uint8_t> costs{0U, 254U, 0U};
  const std::vector<std::size_t> safe{0U};
  const std::vector<HistoryHazard> hazards;
  const HistorySearchConfig config{};

  EXPECT_DOUBLE_EQ(
    exactHistoryReturnProbability(width, height, costs, 2U, safe, hazards, 0U, config),
    0.0);
}

TEST(HistoryGridSearch, SameCellReliabilityDependsOnActivatedHistory)
{
  const std::size_t width = 5;
  const std::size_t height = 3;
  const std::vector<std::uint8_t> costs(width * height, 0U);
  const std::vector<std::size_t> safe{5U};  // (0,1)
  const std::vector<HistoryHazard> hazards{{6U, 7U, 5U, 0.8}};
  const HistorySearchConfig config{};

  EXPECT_DOUBLE_EQ(
    exactHistoryReturnProbability(width, height, costs, 7U, safe, hazards, 0U, config),
    1.0);
  EXPECT_NEAR(
    exactHistoryReturnProbability(width, height, costs, 7U, safe, hazards, 1U, config),
    0.2,
    1.0e-12);
}

TEST(HistoryGridSearch, PlannerAvoidsActionTriggeredReturnClosure)
{
  const std::size_t width = 5;
  const std::size_t height = 3;
  const std::vector<std::uint8_t> costs(width * height, 0U);
  const std::vector<std::size_t> safe{5U};
  const std::vector<HistoryHazard> hazards{{6U, 7U, 5U, 0.8}};
  HistorySearchConfig config;
  config.recoverability_weight = 4.0;

  const auto result = planHistoryGridPath(
    width, height, costs, 5U, 9U, safe, hazards, 0U, config);

  ASSERT_TRUE(result.success);
  EXPECT_EQ(result.path.front(), 5U);
  EXPECT_EQ(result.path.back(), 9U);
  EXPECT_EQ(result.final_active_mask, 0U);
  EXPECT_DOUBLE_EQ(result.final_return_probability, 1.0);
  EXPECT_TRUE(std::find(result.path.begin(), result.path.end(), 7U) == result.path.end() ||
    std::find(result.path.begin(), result.path.end(), 6U) == result.path.end());
}

TEST(HistoryGridSearch, OnlineReplanRetainsActivatedMask)
{
  const std::size_t width = 5;
  const std::size_t height = 3;
  const std::vector<std::uint8_t> costs(width * height, 0U);
  const std::vector<std::size_t> safe{5U};
  const std::vector<HistoryHazard> hazards{{6U, 7U, 5U, 0.8}};
  const HistorySearchConfig config{};

  const auto result = planHistoryGridPath(
    width, height, costs, 7U, 9U, safe, hazards, 1U, config);

  ASSERT_TRUE(result.success);
  EXPECT_EQ(result.final_active_mask, 1U);
  EXPECT_NEAR(result.final_return_probability, 0.2, 1.0e-12);
  EXPECT_NEAR(result.minimum_return_probability, 0.2, 1.0e-12);
}


TEST(HistoryGridSearch, SharedClosureCellIsOneLatentEvent)
{
  // Two different executed triggers activate the same physical bridge closure.
  // Activating both must not square the event probability.
  const std::size_t width = 5;
  const std::size_t height = 3;
  std::vector<std::uint8_t> costs(width * height, 254U);
  for (const auto index : std::vector<std::size_t>{5U, 6U, 7U, 8U, 9U, 2U, 3U}) {
    costs[index] = 0U;
  }
  const std::vector<std::size_t> safe{5U};
  const std::vector<HistoryHazard> hazards{
    {7U, 2U, 6U, 0.5},
    {2U, 3U, 6U, 0.5},
  };
  const HistorySearchConfig config{};

  EXPECT_NEAR(
    exactHistoryReturnProbability(width, height, costs, 9U, safe, hazards, 0b11U, config),
    0.5,
    1.0e-12);
}

TEST(HistoryGridSearch, SharedClosureCellRejectsConflictingProbabilities)
{
  const std::size_t width = 5;
  const std::size_t height = 3;
  const std::vector<std::uint8_t> costs(width * height, 0U);
  const std::vector<std::size_t> safe{5U};
  const std::vector<HistoryHazard> hazards{
    {6U, 7U, 5U, 0.4},
    {7U, 8U, 5U, 0.7},
  };
  const HistorySearchConfig config{};

  EXPECT_THROW(
    exactHistoryReturnProbability(width, height, costs, 9U, safe, hazards, 0b11U, config),
    std::invalid_argument);
}


TEST(HistoryGridSearch, JointMatchedMarginalsAndHardConstraint)
{
  const std::vector<std::uint8_t> costs{0,0,0,0,0,0,254,254,254,0,0,0,0,0,0};
  const std::vector<HistoryHazard> hazards{{1U,2U,2U,0.5},{2U,3U,12U,0.5}};
  HistorySearchConfig config;
  config.recoverability_weight = 8.0;
  config.joint_outcomes = {{{},0.5},{{2U,12U},0.5}};
  EXPECT_DOUBLE_EQ(exactHistoryReturnProbability(5,3,costs,9,{0},hazards,3,config),0.5);
  EXPECT_DOUBLE_EQ(exactHistoryReturnProbability(5,3,costs,2,{0},hazards,3,config),1.0);
  EXPECT_DOUBLE_EQ(exactHistoryReturnProbability(5,3,costs,9,{0},hazards,1,config),1.0);
  auto positive = planHistoryGridPath(5,3,costs,0,9,{0},hazards,0,config);
  ASSERT_TRUE(positive.success);
  EXPECT_EQ(positive.path.size(),8U);
  config.minimum_return_probability = 0.9;
  EXPECT_FALSE(planHistoryGridPath(5,3,costs,9,9,{0},hazards,3,config).success);
  auto hard_positive = planHistoryGridPath(5,3,costs,0,9,{0},hazards,0,config);
  ASSERT_TRUE(hard_positive.success);
  EXPECT_EQ(hard_positive.path.size(),8U);
  config.joint_outcomes = {{{2U},0.5},{{12U},0.5}};
  auto negative = planHistoryGridPath(5,3,costs,0,9,{0},hazards,0,config);
  ASSERT_TRUE(negative.success);
  EXPECT_EQ(negative.path.size(),6U);
  EXPECT_EQ(negative.final_active_mask,3U);
  EXPECT_DOUBLE_EQ(negative.minimum_return_probability,1.0);
}

TEST(HistoryGridSearch, JointValidationRejectsInvalidFullDistributionEvenWithoutActivation)
{
  const std::vector<std::uint8_t> costs(5,0);
  const std::vector<HistoryHazard> hazards{{0,1,1,0.5},{1,2,2,0.5}};
  HistorySearchConfig config;
  for (const auto & outcomes : std::vector<std::vector<dynnav_nav2_cpp::HistoryJointOutcome>>{
      {{{},0.4},{{1,2},0.5}}, {{{},0.5},{{1,4},0.5}},
      {{{},0.5},{{1,1},0.5}}, {{{},0.5},{{},0.5}},
      {{{},0.5},{{1},0.5}}, {{{},-0.1},{{1,2},1.1}}})
  {
    config.joint_outcomes = outcomes;
    EXPECT_THROW(exactHistoryReturnProbability(5,1,costs,4,{0},hazards,0,config),
      std::invalid_argument);
  }
}

TEST(HistoryGridSearch, JointZeroProbabilityConditioningFailsExplicitly)
{
  const std::vector<std::uint8_t> costs(3,0);
  const std::vector<HistoryHazard> hazards{{0,1,1,1.0}};
  HistorySearchConfig config;
  config.joint_outcomes = {{{1},1.0}};
  EXPECT_THROW(exactHistoryReturnProbability(3,1,costs,1,{0},hazards,1,config),
    std::invalid_argument);
}

TEST(HistoryGridSearch, JointParameterParserRejectsMalformedInputs)
{
  const auto parsed = dynnav_nav2_cpp::parseHistoryJointOutcomes("none@0.5;2:0,2:2@0.5",5,3);
  ASSERT_EQ(parsed.size(),2U);
  EXPECT_EQ(parsed[1].closed_indices,(std::vector<std::size_t>{2,12}));
  EXPECT_DOUBLE_EQ(parsed[1].probability,0.5);
  for (const auto & raw : {"none@0.5;", "none@@0.5", "2:0@0.5junk", "-1:0@1", "none@nan"})
  {
    EXPECT_THROW(dynnav_nav2_cpp::parseHistoryJointOutcomes(raw,5,3),std::invalid_argument);
  }
  EXPECT_THROW(dynnav_nav2_cpp::parseHistoryJointOutcomes("5:0@1",5,3),std::out_of_range);
}

}  // namespace
