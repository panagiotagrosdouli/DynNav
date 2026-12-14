#include "gtest/gtest.h"
#include "dynnav_nav2_cpp/c01_ergo_search.hpp"
#include <random>
#include <queue>

using namespace dynnav_nav2_cpp::c01;
TEST(C01, UnknownInflatedAndOccupiedAreBlocked) {
  std::vector<unsigned char> grid={0,1,0,0,255,0,0,254,0};
  EXPECT_TRUE(search(grid,3,3,0,2,true).path.empty());
  EXPECT_TRUE(search(grid,3,3,1,2,true).path.empty());
}
TEST(C01, Cancellation) {
  std::vector<unsigned char> grid(25,0);
  EXPECT_TRUE(search(grid,5,5,0,24,true,[]{return true;}).cancelled);
}
TEST(C01, IndependentBfsParity) {
  std::mt19937 rng(17);
  for(int seed=0;seed<100;++seed) {
    constexpr int w=19,h=13,n=w*h;
    std::vector<unsigned char> grid(n,0);
    for(auto& c:grid) {if(rng()%5==0) {c=254;}}
    grid[0]=grid[n-1]=0;
    std::vector<int> d(n,-1); std::queue<int> q; d[0]=0;q.push(0);
    while(!q.empty()) {
      int p=q.front();q.pop();int x=p%w,y=p/w;
      int next[]={x+1<w?p+1:-1,x>0?p-1:-1,y+1<h?p+w:-1,y>0?p-w:-1};
      for(int v:next) {if(v>=0 && grid[v]==0 && d[v]<0) {d[v]=d[p]+1;q.push(v);}}
    }
    for(bool learned:{false,true}) {
      auto r=search(grid,w,h,0,n-1,learned);
      if(d[n-1]<0) {EXPECT_TRUE(r.path.empty());continue;}
      ASSERT_FALSE(r.path.empty());EXPECT_EQ(r.path.size(),std::size_t(d[n-1]+1));
      EXPECT_EQ(r.path.front(),0);EXPECT_EQ(r.path.back(),n-1);
      EXPECT_EQ(r.neural_calls>0,learned);
      for(std::size_t i=1;i<r.path.size();++i) {
        EXPECT_EQ(manhattan(r.path[i-1],r.path[i],w),1);EXPECT_EQ(grid[r.path[i]],0);
      }
    }
  }
}
