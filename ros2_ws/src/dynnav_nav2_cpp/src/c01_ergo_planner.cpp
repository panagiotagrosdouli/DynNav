#include "dynnav_nav2_cpp/c01_ergo_search.hpp"
#include <chrono>
#include <memory>
#include <mutex>
#include <string>
#include <utility>
#include "nav2_core/global_planner.hpp"
#include "nav2_core/planner_exceptions.hpp"
#include "nav2_costmap_2d/costmap_2d_ros.hpp"
#include "nav2_util/node_utils.hpp"
#include "pluginlib/class_list_macros.hpp"
#include "tf2_ros/buffer.h"

namespace dynnav_nav2_cpp {
class C01ErgoPlanner final : public nav2_core::GlobalPlanner {
public:
  void configure(const rclcpp_lifecycle::LifecycleNode::WeakPtr& parent,
      std::string name, std::shared_ptr<tf2_ros::Buffer>,
      std::shared_ptr<nav2_costmap_2d::Costmap2DROS> costmap) override {
    auto node=parent.lock();
    if (!node || !costmap) {throw nav2_core::PlannerException("C01 missing parent/costmap");}
    node_=parent; name_=std::move(name); costmap_=std::move(costmap);
    nav2_util::declare_parameter_if_not_declared(node,name_+".learned",rclcpp::ParameterValue(true));
    node->get_parameter(name_+".learned",learned_);
    RCLCPP_INFO(node->get_logger(),"C01 configured: learned=%d model_git_blob=%s seed=11",learned_,c01::checkpoint_blob);
  }
  void activate() override {}
  void deactivate() override {}
  void cleanup() override {costmap_.reset();}
  nav_msgs::msg::Path createPlan(const geometry_msgs::msg::PoseStamped& start,
      const geometry_msgs::msg::PoseStamped& goal, std::function<bool()> cancel) override {
    auto node=node_.lock();
    if (!node || !costmap_) {throw nav2_core::PlannerException("C01 not configured");}
    const auto frame=costmap_->getGlobalFrameID();
    if (start.header.frame_id!=frame || goal.header.frame_id!=frame ||
        !std::isfinite(start.pose.position.x) || !std::isfinite(start.pose.position.y) ||
        !std::isfinite(goal.pose.position.x) || !std::isfinite(goal.pose.position.y) ||
        !costmap_->isCurrent()) {
      throw nav2_core::PlannerException("C01 requires finite poses in current global costmap frame");
    }
    auto* cm=costmap_->getCostmap();
    unsigned int sx,sy,gx,gy,w,h;
    double ox,oy,res;
    std::vector<unsigned char> data;
    {
      std::unique_lock<nav2_costmap_2d::Costmap2D::mutex_t> lock(*cm->getMutex());
      w=cm->getSizeInCellsX(); h=cm->getSizeInCellsY();
      ox=cm->getOriginX();oy=cm->getOriginY();res=cm->getResolution();
      if (!w || !h || std::uint64_t(w)*h>2000000 || !std::isfinite(res) || res<=0 ||
          !cm->worldToMap(start.pose.position.x,start.pose.position.y,sx,sy) ||
          !cm->worldToMap(goal.pose.position.x,goal.pose.position.y,gx,gy)) {
        throw nav2_core::PlannerException("C01 invalid grid or endpoints");
      }
      data.assign(cm->getCharMap(),cm->getCharMap()+std::size_t(w)*h);
    }
    const auto t0=std::chrono::steady_clock::now();
    const auto r=c01::search(data,w,h,sy*w+sx,gy*w+gx,learned_,cancel);
    if (r.cancelled || (cancel && cancel())) {
      throw nav2_core::PlannerCancelled("C01 planning cancelled");
    }
    if (r.path.empty()) {
      throw nav2_core::NoValidPathCouldBeFound("C01 no valid observed-free path");
    }
    nav_msgs::msg::Path path;
    path.header.frame_id=frame;path.header.stamp=node->now();
    {
      std::unique_lock<nav2_costmap_2d::Costmap2D::mutex_t> lock(*cm->getMutex());
      if (w!=cm->getSizeInCellsX() || h!=cm->getSizeInCellsY() ||
          ox!=cm->getOriginX() || oy!=cm->getOriginY() || res!=cm->getResolution()) {
        throw nav2_core::PlannerException("C01 costmap geometry changed during search");
      }
      for (const int p:r.path) {
        if (cm->getCost(p%w,p/w)!=0) {
          throw nav2_core::PlannerException("C01 path invalidated by costmap update");
        }
        geometry_msgs::msg::PoseStamped pose;
        pose.header=path.header;pose.pose.orientation.w=1.0;
        cm->mapToWorld(p%w,p/w,pose.pose.position.x,pose.pose.position.y);
        path.poses.push_back(pose);
      }
    }
    // Preserve cell-center transitions; connect exact start and goal within their free cells.
    auto first=start;first.header=path.header;
    auto last=goal;last.header=path.header;
    const auto distinct=[](const auto& a, const auto& b) {
      return std::hypot(a.pose.position.x-b.pose.position.x,
                        a.pose.position.y-b.pose.position.y)>1e-9;
    };
    if (distinct(first,path.poses.front())) {path.poses.insert(path.poses.begin(),first);}
    else {path.poses.front()=first;}
    if (distinct(last,path.poses.back())) {path.poses.push_back(last);}
    else {path.poses.back()=last;}
    for (std::size_t i=0;i+1<path.poses.size();++i) {
      const auto& a=path.poses[i].pose.position;const auto& b=path.poses[i+1].pose.position;
      if (std::hypot(b.x-a.x,b.y-a.y)>1e-9) {
        const double yaw=std::atan2(b.y-a.y,b.x-a.x);
        auto& q=path.poses[i].pose.orientation;q.x=q.y=0.;q.z=std::sin(yaw/2);q.w=std::cos(yaw/2);
      }
    }
    const double ms=std::chrono::duration<double,std::milli>(std::chrono::steady_clock::now()-t0).count();
    RCLCPP_INFO(node->get_logger(),"C01 planner=%s learned=%d model_git_blob=%s cost_cells=%zu expansions=%zu neural_calls=%zu elapsed_ms=%.3f",
      name_.c_str(),learned_,c01::checkpoint_blob,r.path.size()-1,r.expansions,r.neural_calls,ms);
    return path;
  }
private:
  rclcpp_lifecycle::LifecycleNode::WeakPtr node_;
  std::string name_;
  std::shared_ptr<nav2_costmap_2d::Costmap2DROS> costmap_;
  bool learned_{true};
};
}
PLUGINLIB_EXPORT_CLASS(dynnav_nav2_cpp::C01ErgoPlanner,nav2_core::GlobalPlanner)
