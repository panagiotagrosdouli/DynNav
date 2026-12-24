#include <rclcpp/rclcpp.hpp>
#include <geometry_msgs/msg/twist_stamped.hpp>
#include <std_msgs/msg/float64.hpp>
#include <cmath>
#include <chrono>
#include <std_msgs/msg/bool.hpp>
namespace h1 {
#include "native_h1.hpp"
}
namespace h3 {
#include "native_h3.hpp"
}
class RadiusNode : public rclcpp::Node {
public:
 RadiusNode():Node("c02_native_radius"){
  auto h=declare_parameter<int>("horizon",1);
  if(h!=1 && h!=3) throw std::invalid_argument("horizon must be 1 or 3");
  timeout=declare_parameter<double>("timeout_sec",0.5);
  if(!std::isfinite(timeout)||timeout<=0) throw std::invalid_argument("invalid timeout");
  valid=create_publisher<std_msgs::msg::Bool>("c02/radius_valid",10);
  timer=create_wall_timer(std::chrono::milliseconds(50),[this](){if(!seen||std::chrono::duration<double>(std::chrono::steady_clock::now()-last).count()>timeout) publish_valid(false);});
  pub=create_publisher<std_msgs::msg::Float64>("c02/radius",10);
  sub=create_subscription<geometry_msgs::msg::TwistStamped>("c02/odometry_twist",10,[this,h](geometry_msgs::msg::TwistStamped::ConstSharedPtr m){
   auto v=m->twist.linear.x,w=m->twist.angular.z;
   if(!std::isfinite(v)||!std::isfinite(w)){RCLCPP_WARN(get_logger(),"Invalid twist");seen=false;publish_valid(false);return;}
   std_msgs::msg::Float64 out;out.data=h==1?h1::radius(v,w):h3::radius(v,w);
   if(std::isfinite(out.data)&&out.data>=0){pub->publish(out);last=std::chrono::steady_clock::now();seen=true;publish_valid(true);}else{seen=false;publish_valid(false);}
  });
 }
private:
 void publish_valid(bool v){std_msgs::msg::Bool m;m.data=v;valid->publish(m);}
 double timeout;bool seen=false;std::chrono::steady_clock::time_point last;
 rclcpp::TimerBase::SharedPtr timer;
 rclcpp::Publisher<std_msgs::msg::Bool>::SharedPtr valid;
 rclcpp::Publisher<std_msgs::msg::Float64>::SharedPtr pub;
 rclcpp::Subscription<geometry_msgs::msg::TwistStamped>::SharedPtr sub;
};
int main(int argc,char**argv){rclcpp::init(argc,argv);rclcpp::spin(std::make_shared<RadiusNode>());rclcpp::shutdown();}
