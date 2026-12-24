#include <rclcpp/rclcpp.hpp>
#include <geometry_msgs/msg/twist_stamped.hpp>
#include <std_msgs/msg/float64.hpp>
#include <cmath>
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
  pub=create_publisher<std_msgs::msg::Float64>("c02/radius",10);
  sub=create_subscription<geometry_msgs::msg::TwistStamped>("c02/odometry_twist",10,[this,h](geometry_msgs::msg::TwistStamped::ConstSharedPtr m){
   auto v=m->twist.linear.x,w=m->twist.angular.z;
   if(!std::isfinite(v)||!std::isfinite(w)){RCLCPP_WARN(get_logger(),"Invalid twist");return;}
   std_msgs::msg::Float64 out;out.data=h==1?h1::radius(v,w):h3::radius(v,w);
   if(std::isfinite(out.data)&&out.data>=0)pub->publish(out);
  });
 }
private:
 rclcpp::Publisher<std_msgs::msg::Float64>::SharedPtr pub;
 rclcpp::Subscription<geometry_msgs::msg::TwistStamped>::SharedPtr sub;
};
int main(int argc,char**argv){rclcpp::init(argc,argv);rclcpp::spin(std::make_shared<RadiusNode>());rclcpp::shutdown();}
