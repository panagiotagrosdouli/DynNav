// Experimental C01 replication with a new seed and matched controls.
#include "native_reusable_lazy.hpp"
#include <chrono>
#include <iostream>
#include <queue>
#include <random>
#include <string>
#include <vector>

using Grid = std::vector<unsigned char>;
int bfs(const Grid& grid, int w, int h, int start, int goal) {
  std::vector<int> d(grid.size(), -1);
  std::queue<int> q;
  q.push(start); d[start] = 0;
  while (!q.empty()) {
    int p=q.front(); q.pop();
    if (p==goal) return d[p];
    int x=p%w, y=p/w;
    for (int n : {x+1<w?p+1:-1,x>0?p-1:-1,y+1<h?p+w:-1,y>0?p-w:-1}) {
      if (n>=0 && grid[n]==0 && d[n]<0) {d[n]=d[p]+1; q.push(n);}
    }
  }
  return -1;
}
bool valid(const Grid& grid,int w,int start,int goal,const std::vector<int>& path,int expected) {
  if (expected<0) return path.empty();
  if (path.empty() || path.front()!=start || path.back()!=goal ||
      path.size()!=static_cast<std::size_t>(expected+1)) return false;
  for (std::size_t i=0;i<path.size();++i) {
    int p=path[i];
    if (p<0 || static_cast<std::size_t>(p)>=grid.size() || grid[p]!=0) return false;
    if (i && (std::abs(p%w-path[i-1]%w)+std::abs(p/w-path[i-1]/w)!=1)) return false;
  }
  return true;
}
int main(int argc, char** argv) {
  const int only=argc==2?std::stoi(argv[1]):-1;
  int w,h;
  if (!(std::cin>>w>>h) || w<=0 || h<=0 || std::int64_t(w)*h>2000000) return 2;
  std::cin.ignore(std::numeric_limits<std::streamsize>::max(),'\n');
  Grid grid(static_cast<std::size_t>(w)*h);
  if (!std::cin.read(reinterpret_cast<char*>(grid.data()),grid.size())) return 2;
  std::vector<int> free;
  for (std::size_t i=0;i<grid.size();++i) if (grid[i]==0) free.push_back(static_cast<int>(i));
  if (free.size()<2) return 2;
  std::mt19937 rng(20261226);
  bool ok=true;
  std::cout<<"query,start,goal,repeat,order,learned,bfs_cost,cost,expansions,neural_calls,elapsed_ns,valid\n";
  for (int query=0;query<128;++query) {
    auto si=rng()%free.size(), gi=rng()%(free.size()-1);
    if (gi>=si) ++gi;
    int start=free[si], goal=free[gi], expected=bfs(grid,w,h,start,goal);
    int attempts=0;
    while(expected<20) {
      if(++attempts>10000) return 3;
      start=free[rng()%free.size()]; goal=free[rng()%free.size()];
      expected=bfs(grid,w,h,start,goal);
    }
    // Warm up both implementations once, outside measurements.
    for (int learned : {7,11,12}) {
      if(only>=0 && learned!=only) continue;
      const auto r=dynnav_nav2_cpp::c01::search(grid,w,h,start,goal,learned);
      ok=ok && valid(grid,w,start,goal,r.path,expected);
    }
    for (int rep=0;rep<12;++rep) {
      for (int order=0;order<3;++order) {
        const int learned=std::vector<int>{7,11,12}[(order+rep+query)%3];
        if(only>=0 && learned!=only) continue;
        const auto begin=std::chrono::steady_clock::now();
        const auto r=dynnav_nav2_cpp::c01::search(grid,w,h,start,goal,learned);
        const auto ns=std::chrono::duration_cast<std::chrono::nanoseconds>(
          std::chrono::steady_clock::now()-begin).count();
        const bool pass=!r.cancelled && valid(grid,w,start,goal,r.path,expected);
        ok=ok && pass;
        const int cost=r.path.empty()?-1:static_cast<int>(r.path.size())-1;
        std::cout<<query<<','<<start<<','<<goal<<','<<rep<<','<<order<<','<<learned<<','
          <<expected<<','<<cost<<','<<r.expansions<<','<<r.neural_calls<<','<<ns<<','<<pass<<'\n';
      }
    }
  }
  return ok?0:1;
}
