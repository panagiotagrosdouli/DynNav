#include <cmath>
#include <iostream>
#include <vector>
#include <algorithm>
#include <iomanip>
int main(){int h;while(std::cin>>h){std::vector<int> g(81*81,-1);for(int j=0;j<h;++j){double ox,oy,a;std::cin>>ox>>oy>>a;std::vector<int> occ;for(int i=0;i<360;++i){double r;std::cin>>r;if(!std::isfinite(r)||r<=0)continue;double t=-std::acos(-1.)/2+i*(std::acos(-1.)/359)+a,c=std::cos(t),s=std::sin(t);for(int k=0;k*.05<std::min(r,4.);++k){double d=k*.05;int x=std::floor((ox+d*c)/.1)+40,y=std::floor((oy+d*s)/.1)+40;if(x>=0&&x<81&&y>=0&&y<81)g[y*81+x]=0;}if(r<=4){int x=std::floor((ox+r*c)/.1)+40,y=std::floor((oy+r*s)/.1)+40;if(x>=0&&x<81&&y>=0&&y<81)occ.push_back(y*81+x);}}for(int i:occ)g[i]=100;}for(int v:g)std::cout<<v<<' ';std::cout<<std::endl;}}
