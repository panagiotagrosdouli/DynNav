#include <rclcpp/rclcpp.hpp>
#include <geometry_msgs/msg/twist_stamped.hpp>
#include <std_msgs/msg/float64.hpp>
#include <cmath>
#include <chrono>
#include <std_msgs/msg/bool.hpp>
#include <geometry_msgs/msg/vector3_stamped.hpp>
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
  max_age=declare_parameter<double>("max_source_age_sec",0.5);
  if(!std::isfinite(max_age)||max_age<=0) throw std::invalid_argument("invalid source age");
  stamped=create_publisher<geometry_msgs::msg::Vector3Stamped>("c02/radius_stamped",10);
  valid=create_publisher<std_msgs::msg::Bool>("c02/radius_valid",10);
  timer=create_wall_timer(std::chrono::milliseconds(50),[this](){if(!seen||std::chrono::duration<double>(std::chrono::steady_clock::now()-last).count()>timeout) publish_valid(false);});
  pub=create_publisher<std_msgs::msg::Float64>("c02/radius",10);
  sub=create_subscription<geometry_msgs::msg::TwistStamped>("c02/odometry_twist",10,[this,h](geometry_msgs::msg::TwistStamped::ConstSharedPtr m){
   auto v=m->twist.linear.x,w=m->twist.angular.z;
   const auto stamp=rclcpp::Time(m->header.stamp,get_clock()->get_clock_type());
   const double age=(now()-stamp).seconds();
   if(stamp.nanoseconds()==0||age<0||age>max_age||(seen_stamp&&stamp.nanoseconds()<=last_stamp)){seen=false;publish_valid(false);return;}
   seen_stamp=true;last_stamp=stamp.nanoseconds();
   if(!std::isfinite(v)||!std::isfinite(w)){RCLCPP_WARN(get_logger(),"Invalid twist");seen=false;publish_valid(false);return;}
   std_msgs::msg::Float64 out;out.data=h==1?h1::radius(v,w):h3::radius(v,w);
   if(std::isfinite(out.data)&&out.data>=0){pub->publish(out);geometry_msgs::msg::Vector3Stamped msg;msg.header=m->header;msg.vector.x=out.data;msg.vector.y=h;msg.vector.z=age;stamped->publish(msg);last=std::chrono::steady_clock::now();seen=true;publish_valid(true);}else{seen=false;publish_valid(false);}
  });
 }
private:
 void publish_valid(bool v){std_msgs::msg::Bool m;m.data=v;valid->publish(m);if(!v){geometry_msgs::msg::Vector3Stamped invalid;invalid.header.stamp=now();invalid.vector.x=-1;invalid.vector.y=0;invalid.vector.z=0;stamped->publish(invalid);}}
 double max_age;bool seen_stamp=false;int64_t last_stamp=0;
 rclcpp::Publisher<geometry_msgs::msg::Vector3Stamped>::SharedPtr stamped;
 double timeout;bool seen=false;std::chrono::steady_clock::time_point last;
 rclcpp::TimerBase::SharedPtr timer;
 rclcpp::Publisher<std_msgs::msg::Bool>::SharedPtr valid;
 rclcpp::Publisher<std_msgs::msg::Float64>::SharedPtr pub;
 rclcpp::Subscription<geometry_msgs::msg::TwistStamped>::SharedPtr sub;
};
int main(int argc,char**argv){rclcpp::init(argc,argv);rclcpp::spin(std::make_shared<RadiusNode>());rclcpp::shutdown();}
