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
using dynnav_nav2_cpp::robustPairwiseHistoryReturnProbability;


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


TEST(HistoryGridSearch, RobustPairwiseParallelReturnUsesWorstCaseJointClosure)
{
  const std::size_t width = 3;
  const std::size_t height = 3;
  std::vector<std::uint8_t> costs(width * height, 0U);
  costs[4U] = 254U;
  const std::vector<std::size_t> safe{3U};
  const std::vector<HistoryHazard> hazards{
    {2U, 1U, 1U, 0.5},
    {8U, 7U, 7U, 0.5},
  };
  HistorySearchConfig independent;
  HistorySearchConfig robust;
  robust.robust_pairwise_dependence = true;
  robust.max_hazard_cells = 2U;

  EXPECT_NEAR(
    exactHistoryReturnProbability(width, height, costs, 5U, safe, hazards, 3U, independent),
    0.75,
    1.0e-12);
  EXPECT_NEAR(
    robustPairwiseHistoryReturnProbability(width, height, costs, 5U, safe, hazards, 3U, robust),
    0.5,
    1.0e-12);

  robust.pairwise_joint_lower = 0.0;
  robust.pairwise_joint_upper = 0.0;
  EXPECT_NEAR(
    robustPairwiseHistoryReturnProbability(width, height, costs, 5U, safe, hazards, 3U, robust),
    1.0,
    1.0e-12);
}

TEST(HistoryGridSearch, RobustPairwiseSerialReturnHasOppositeDependenceSensitivity)
{
  const std::size_t width = 4;
  const std::size_t height = 1;
  const std::vector<std::uint8_t> costs(width * height, 0U);
  const std::vector<std::size_t> safe{0U};
  const std::vector<HistoryHazard> hazards{
    {0U, 1U, 1U, 0.5},
    {2U, 3U, 2U, 0.5},
  };
  HistorySearchConfig robust;
  robust.robust_pairwise_dependence = true;
  robust.max_hazard_cells = 2U;

  EXPECT_NEAR(
    robustPairwiseHistoryReturnProbability(width, height, costs, 3U, safe, hazards, 3U, robust),
    0.0,
    1.0e-12);

  robust.pairwise_joint_lower = 0.5;
  robust.pairwise_joint_upper = 0.5;
  EXPECT_NEAR(
    robustPairwiseHistoryReturnProbability(width, height, costs, 3U, safe, hazards, 3U, robust),
    0.5,
    1.0e-12);
}

TEST(HistoryGridSearch, RobustPairwisePlannerChoosesTriggerFreeDetour)
{
  const std::size_t width = 5;
  const std::size_t height = 3;
  std::vector<std::uint8_t> costs(width * height, 254U);
  for (std::size_t x = 0; x < width; ++x) {
    costs[x] = 0U;
    costs[10U + x] = 0U;
  }
  costs[5U] = 0U;
  costs[9U] = 0U;

  const std::vector<std::size_t> safe{0U};
  const std::vector<HistoryHazard> hazards{
    {2U, 3U, 1U, 0.5},
    {3U, 4U, 11U, 0.5},
  };

  HistorySearchConfig independent;
  independent.recoverability_weight = 12.0;
  independent.max_hazard_cells = 2U;
  const auto independent_result = planHistoryGridPath(
    width, height, costs, 0U, 4U, safe, hazards, 0U, independent);

  HistorySearchConfig robust;
  robust.recoverability_weight = 12.0;
  robust.robust_pairwise_dependence = true;
  robust.max_hazard_cells = 2U;
  const auto robust_result = planHistoryGridPath(
    width, height, costs, 0U, 4U, safe, hazards, 0U, robust);

  ASSERT_TRUE(independent_result.success);
  ASSERT_TRUE(robust_result.success);
  EXPECT_EQ(independent_result.path.size() - 1U, 4U);
  EXPECT_EQ(independent_result.final_active_mask, 3U);
  EXPECT_NEAR(independent_result.final_return_probability, 0.75, 1.0e-12);

  EXPECT_EQ(robust_result.path.size() - 1U, 8U);
  EXPECT_EQ(robust_result.final_active_mask, 0U);
  EXPECT_DOUBLE_EQ(robust_result.final_return_probability, 1.0);
}


TEST(HistoryGridSearch, MultiCellClosureFootprintCanSealWideCorridor)
{
  const std::size_t width = 5;
  const std::size_t height = 5;
  const std::vector<std::uint8_t> costs(width * height, 0U);
  const std::vector<std::size_t> safe{10U, 15U, 20U};
  HistoryHazard hazard{7U, 8U, 1U, 1.0};
  hazard.closure_indices = {1U, 6U, 11U, 16U, 21U};
  const std::vector<HistoryHazard> hazards{hazard};
  const HistorySearchConfig config{};

  EXPECT_DOUBLE_EQ(
    exactHistoryReturnProbability(width, height, costs, 14U, safe, hazards, 0U, config),
    1.0);
  EXPECT_DOUBLE_EQ(
    exactHistoryReturnProbability(width, height, costs, 14U, safe, hazards, 1U, config),
    0.0);
}


TEST(HistoryGridSearch, AnyEdgeInTriggerGateActivatesSameHazard)
{
  const std::size_t width = 5;
  const std::size_t height = 4;
  const std::vector<std::uint8_t> costs(width * height, 0U);
  const std::vector<std::size_t> safe{10U};

  HistoryHazard hazard{6U, 7U, 5U, 0.5};
  hazard.trigger_edges = {
    {6U, 7U},
    {11U, 12U},
    {16U, 17U},
  };
  const std::vector<HistoryHazard> hazards{hazard};
  const HistorySearchConfig config{};

  const auto middle_gate = planHistoryGridPath(
    width, height, costs, 11U, 12U, safe, hazards, 0U, config);

  ASSERT_TRUE(middle_gate.success);
  ASSERT_EQ(middle_gate.path.size(), 2U);
  EXPECT_EQ(middle_gate.path[0], 11U);
  EXPECT_EQ(middle_gate.path[1], 12U);
  EXPECT_EQ(middle_gate.final_active_mask, 1U);
}

TEST(HistoryGridSearch, SharedMultiCellFootprintRemainsOneLatentEvent)
{
  const std::vector<std::uint8_t> costs(6U, 0U);
  HistoryHazard first{0U, 1U, 2U, 0.5};
  first.closure_indices = {2U, 3U};
  HistoryHazard second{4U, 5U, 3U, 0.5};
  second.closure_indices = {3U, 2U};
  const std::vector<HistoryHazard> hazards{first, second};
  HistorySearchConfig config;
  EXPECT_NEAR(exactHistoryReturnProbability(6U, 1U, costs, 5U, {0U}, hazards, 3U, config),
    0.5, 1.0e-12);
  config.robust_pairwise_dependence = true;
  EXPECT_NEAR(robustPairwiseHistoryReturnProbability(6U, 1U, costs, 5U, {0U}, hazards, 3U, config),
    0.5, 1.0e-12);
  config.pairwise_joint_upper = 0.4;
  EXPECT_THROW(robustPairwiseHistoryReturnProbability(6U, 1U, costs, 5U, {0U}, hazards, 3U, config),
    std::invalid_argument);
}

TEST(HistoryGridSearch, JointLawWithAmbiguityOrMultiCellFootprintIsRejected)
{
  const std::vector<std::uint8_t> costs(4U, 0U);
  HistoryHazard hazard{0U, 1U, 2U, 0.5};
  HistorySearchConfig config;
  config.joint_outcomes = {{{}, 0.5}, {{2U}, 0.5}};
  config.robust_pairwise_dependence = true;
  EXPECT_THROW(exactHistoryReturnProbability(4U, 1U, costs, 3U, {0U}, {hazard}, 1U, config),
    std::invalid_argument);
  config.robust_pairwise_dependence = false;
  hazard.closure_indices = {2U, 3U};
  EXPECT_THROW(exactHistoryReturnProbability(4U, 1U, costs, 3U, {0U}, {hazard}, 1U, config),
    std::invalid_argument);
}

TEST(HistoryGridSearch, CachedOracleMatchesPublicProbabilityBounds)
{
  const std::vector<std::uint8_t> costs(8U, 0U);
  const std::vector<std::size_t> safe{0U};
  const std::vector<HistoryHazard> hazards{
    {0U, 1U, 4U, 0.1},
    {1U, 2U, 5U, 0.2},
    {2U, 3U, 6U, 0.3},
  };
  const HistorySearchConfig config{};
  for (std::uint64_t mask = 0U; mask < 8U; ++mask) {
    for (std::size_t cell = 0U; cell < costs.size(); ++cell) {
      const auto result = planHistoryGridPath(8U, 1U, costs, cell, cell, safe, hazards, mask, config);
      ASSERT_TRUE(result.success);
      EXPECT_GE(result.final_return_probability, 0.0);
      EXPECT_LE(result.final_return_probability, 1.0);
      EXPECT_NEAR(result.final_return_probability,
        exactHistoryReturnProbability(8U, 1U, costs, cell, safe, hazards, mask, config),
        1.0e-12);
    }
  }
}

}  // namespace

TEST(HistoryGridSearch, CachedJointLawSearchMatchesTheExactOracle)
{
  // Wall with two gaps; the common-cause law closes both or neither.
  const std::size_t width = 7, height = 5;
  std::vector<std::uint8_t> costs(width * height, 0);
  for (std::size_t y = 0; y < height; ++y) {
    if (y != 0 && y != 4) {costs[y * width + 3] = 254;}
  }
  const std::size_t top = 3, bottom = 4 * width + 3, safe = 2 * width;
  const std::vector<dynnav_nav2_cpp::HistoryHazard> hazards{
    {top, top + 1, top, .5}, {bottom, bottom + 1, bottom, .5}};
  dynnav_nav2_cpp::HistorySearchConfig config;
  config.allow_unknown = false;
  config.recoverability_weight = 8.0;
  config.joint_outcomes = {{{}, .5}, {{top, bottom}, .5}};
  const auto result = dynnav_nav2_cpp::planHistoryGridPath(
    width, height, costs, safe, 2 * width + 6, {safe}, hazards, 0U, config);
  ASSERT_TRUE(result.success);
  const auto exact = [&](const std::size_t cell, const std::uint64_t mask) {
      return dynnav_nav2_cpp::exactHistoryReturnProbability(
        width, height, costs, cell, {safe}, hazards, mask, config);
    };
  EXPECT_DOUBLE_EQ(result.final_return_probability, exact(result.path.back(), result.final_active_mask));
  double cost = 0.0;
  std::uint64_t mask = 0U;
  for (std::size_t i = 1; i < result.path.size(); ++i) {
    for (std::size_t h = 0; h < hazards.size(); ++h) {
      if (result.path[i - 1] == hazards[h].source_index && result.path[i] == hazards[h].target_index) {
        mask |= 1ULL << h;
      }
    }
    cost += 1.0 + 8.0 * (1.0 - exact(result.path[i], mask));
  }
  EXPECT_NEAR(result.total_cost, cost, 1e-9);
}
