#pragma once
#include <algorithm>
#include <cmath>
#include <cstddef>
#include <cstdint>
#include <functional>
#include <limits>
#include <queue>
#include <stdexcept>
#include <tuple>
#include <vector>
#include <unordered_map>
#include "dynnav_nav2_cpp/c01_atlas_weights.hpp"

namespace dynnav_nav2_cpp::c01 {
inline int manhattan(int a, int b, int width) {
  return std::abs(a % width - b % width) + std::abs(a / width - b / width);
}
// Exact architecture and feature order of scripts/research_missions/atlas_checkpoint.py.
// Lower predicted score is preferred only within an equal admissible f plateau.
inline double score(int cell, int goal, int width) {
  double f[] = {double(cell / width), double(cell % width),
    double(goal / width), double(goal % width), double(manhattan(cell, goal, width))};
  double result = intercept;
  for (int i = 0; i < 16; ++i) {
    double v = bias[i];
    for (int j = 0; j < 5; ++j) {v += (f[j] / 200.0) * weights[i][j];}
    result += std::max(0.0, v) * output[i];
  }
  return f[4] + 100.0 * result;
}
struct Result {
  std::vector<int> path;
  std::size_t expansions{0};
  std::size_t neural_calls{0};
  bool cancelled{false};
};
inline Result search(const std::vector<unsigned char>& grid, int width, int height,
  int start, int goal, int mode, const std::function<bool()>& cancel = [] {return false;}) {
  if (width <= 0 || height <= 0 || std::int64_t(width)*height > 2000000 ||
      std::int64_t(width)*height != static_cast<std::int64_t>(grid.size())) {
    throw std::invalid_argument("invalid or oversized C01 grid");
  }
  const int n = width*height;
  auto free = [&](int p) {return p >= 0 && p < n && grid[p] == 0;};
  Result result;
  if (!free(start) || !free(goal)) {return result;}
  using Entry = std::tuple<int,double,int,std::size_t,int>;
  std::priority_queue<Entry,std::vector<Entry>,std::greater<Entry>> q;
  std::vector<int> best(n,std::numeric_limits<int>::max()), parent(n,-1);
  std::vector<bool> closed(n,false);
  std::size_t serial = 0;
  std::vector<Entry> reusable_group;
  std::unordered_map<int,double> rank_cache;
  auto push = [&](int p, int g) {
    const bool learned = mode == 1 || (mode >= 2 && mode <= 5 && manhattan(p,goal,width) >= (mode == 2 ? 16 : mode == 3 ? 32 : mode == 4 ? 64 : 128));
    const double dx=p%width-goal%width, dy=p/width-goal/width;
    const double tie = learned ? score(p,goal,width) : (mode == 6 ? std::hypot(dx,dy) : (mode == 7 || mode == 9 || mode == 10 || mode == 11 || mode == 12) ? dx*dx+dy*dy : mode == 8 ? dx*dx+dy*dy+0.05*std::tanh(score(p,goal,width)/200.0) : 0.);
    if (learned || mode == 8) {++result.neural_calls;}
    q.emplace(g+manhattan(p,goal,width),tie,-g,serial++,p);
  };
  best[start]=0; push(start,0);
  while (!q.empty()) {
    if (cancel()) {result.cancelled=true; return result;}
    auto entry=q.top(); q.pop();
    if ((mode == 9 || mode == 10 || ((mode == 11 || mode == 12) && !q.empty() && std::get<0>(q.top()) == std::get<0>(entry) && std::get<1>(q.top()) == std::get<1>(entry))) && !closed[std::get<4>(entry)] && best[std::get<4>(entry)] == -std::get<2>(entry)) {
      std::vector<Entry> local_group;
      auto& group=mode == 12 ? reusable_group : local_group;
      group.clear();group.push_back(entry);
      while (!q.empty() && std::get<0>(q.top()) == std::get<0>(entry) && std::get<1>(q.top()) == std::get<1>(entry)) {
        auto e=q.top(); q.pop();
        if (!closed[std::get<4>(e)] && best[std::get<4>(e)] == -std::get<2>(e)) group.push_back(e);
      }
      if (group.size()>1) {
        std::size_t winner=0; double low=std::numeric_limits<double>::infinity();
        for (std::size_t i=0;i<group.size();++i) {
          const int cell=std::get<4>(group[i]);
          double rank;
          if (mode == 10) {
            auto it=rank_cache.find(cell);
            if(it==rank_cache.end()) {rank=score(cell,goal,width);rank_cache.emplace(cell,rank);++result.neural_calls;}
            else {rank=it->second;}
          } else {rank=score(cell,goal,width);++result.neural_calls;}
          if (rank<low) {low=rank;winner=i;}
        }
        entry=group[winner];
        for (std::size_t i=0;i<group.size();++i) if(i!=winner) q.push(group[i]);
      }
    }
    const int p=std::get<4>(entry), g=-std::get<2>(entry);
    if (closed[p] || best[p]!=g) {continue;}
    closed[p]=true; ++result.expansions;
    if (p==goal) {
      for (int v=p;v!=-1;v=parent[v]) {result.path.push_back(v);}
      std::reverse(result.path.begin(),result.path.end());
      return result;
    }
    const int x=p%width,y=p/width;
    const int next[]={x+1<width?p+1:-1,x>0?p-1:-1,y+1<height?p+width:-1,y>0?p-width:-1};
    for (const int v:next) {
      if (free(v) && g+1<best[v]) {best[v]=g+1;parent[v]=p;push(v,g+1);}
    }
  }
  return result;
}
}
