// Read-only ROS 2 DDS receiver for original recorded sensor messages.
#include <cmath>
#include <cstdint>
#include <cstring>
#include <fstream>
#include <iostream>
#include <memory>
#include <stdexcept>
#include <string>
#include <type_traits>
#include "rclcpp/rclcpp.hpp"
#include "sensor_msgs/msg/laser_scan.hpp"
#include "nav_msgs/msg/odometry.hpp"
#include "std_msgs/msg/u_int64.hpp"

namespace {
class Digest {
  std::uint64_t state_{14695981039346656037ULL};
 public:
  template<class U> void integer(U v) {
    static_assert(std::is_unsigned_v<U>);
    for (std::size_t i = 0; i < sizeof(U); ++i) {
      state_ ^= static_cast<std::uint8_t>(v & 255U);
      state_ *= 1099511628211ULL;
      v >>= 8;
    }
  }
  void scalar(float v) {
    std::uint32_t bits;
    if (std::isnan(v)) bits = 0x7fc00000U;
    else std::memcpy(&bits, &v, sizeof(bits));
    integer(bits);
  }
  void scalar(double v) {
    std::uint64_t bits;
    if (std::isnan(v)) bits = 0x7ff8000000000000ULL;
    else std::memcpy(&bits, &v, sizeof(bits));
    integer(bits);
  }
  void string(const std::string &v) {
    integer(static_cast<std::uint64_t>(v.size()));
    for (unsigned char c : v) integer(static_cast<std::uint8_t>(c));
  }
  template<class Seq> void sequence(const Seq &v) {
    integer(static_cast<std::uint64_t>(v.size()));
    for (const auto x : v) scalar(x);
  }
  void header(const std_msgs::msg::Header &h) {
    integer(static_cast<std::uint32_t>(h.stamp.sec));
    integer(h.stamp.nanosec);
    string(h.frame_id);
  }
  std::uint64_t value() const { return state_; }
};

class Receiver final : public rclcpp::Node {
  std::ofstream out_;
  std::uint64_t scans_{0}, odoms_{0};
  rclcpp::Subscription<sensor_msgs::msg::LaserScan>::SharedPtr scan_;
  rclcpp::Subscription<nav_msgs::msg::Odometry>::SharedPtr odom_;
  rclcpp::Publisher<std_msgs::msg::UInt64>::SharedPtr scan_ack_, odom_ack_;
  void receipt(const char *kind, std::uint64_t index, const std_msgs::msg::Header &h,
               const Digest &d, const rclcpp::Publisher<std_msgs::msg::UInt64>::SharedPtr &ack) {
    out_ << kind << ',' << index << ',' << h.stamp.sec << ',' << h.stamp.nanosec
         << ',' << d.value() << '\n';
    out_.flush();
    if (!out_) throw std::runtime_error("receipt write failed");
    std_msgs::msg::UInt64 a; a.data = d.value(); ack->publish(a);
  }
 public:
  explicit Receiver(const std::string &file) : Node("dynnav_recorded_sensor_cpp"), out_(file) {
    if (!out_) throw std::runtime_error("cannot open receipt file");
    out_ << "kind,index,sec,nanosec,digest\n";
    const auto qos = rclcpp::QoS(10).reliable();
    scan_ack_ = create_publisher<std_msgs::msg::UInt64>("/dynnav/recorded/scan_ack", qos);
    odom_ack_ = create_publisher<std_msgs::msg::UInt64>("/dynnav/recorded/odom_ack", qos);
    scan_ = create_subscription<sensor_msgs::msg::LaserScan>(
      "/dynnav/recorded/scan", qos, [this](const sensor_msgs::msg::LaserScan &m) {
        Digest d; d.header(m.header);
        for (auto v : {m.angle_min,m.angle_max,m.angle_increment,m.time_increment,m.scan_time,m.range_min,m.range_max}) d.scalar(v);
        d.sequence(m.ranges); d.sequence(m.intensities);
        receipt("scan", ++scans_, m.header, d, scan_ack_);
      });
    odom_ = create_subscription<nav_msgs::msg::Odometry>(
      "/dynnav/recorded/odom", qos, [this](const nav_msgs::msg::Odometry &m) {
        Digest d; d.header(m.header); d.string(m.child_frame_id);
        const auto &p=m.pose.pose.position; const auto &q=m.pose.pose.orientation;
        const auto &l=m.twist.twist.linear; const auto &a=m.twist.twist.angular;
        for (auto v : {p.x,p.y,p.z,q.x,q.y,q.z,q.w}) d.scalar(v);
        d.sequence(m.pose.covariance);
        for (auto v : {l.x,l.y,l.z,a.x,a.y,a.z}) d.scalar(v);
        d.sequence(m.twist.covariance);
        receipt("odom", ++odoms_, m.header, d, odom_ack_);
      });
  }
};
}  // namespace

int main(int argc, char **argv) {
  if (argc != 2) { std::cerr << "usage: recorded_sensor_receiver RECEIPTS.csv\n"; return 2; }
  // No control topics, services, transforms or motor commands are published.
  rclcpp::init(argc, argv);
  try { rclcpp::spin(std::make_shared<Receiver>(argv[1])); }
  catch (const std::exception &e) {
    std::cerr << e.what() << '\n';
    rclcpp::shutdown(); return 1;
  }
  rclcpp::shutdown(); return 0;
}
