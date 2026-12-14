"""Export the accepted map snapshot without racing a second DDS subscriber."""
import json
import math


def save(grid,folder):
    w,h=grid.info.width,grid.info.height
    cells=list(grid.data)
    if w<1 or h<1 or len(cells)!=w*h or any(x< -1 or x>100 for x in cells):
        raise ValueError('invalid occupancy grid')
    def pixel(x):
        return 205 if x<0 else 254 if x<=25 else 0 if x>=65 else 205
    pixels=bytes(pixel(x) for y in reversed(range(h)) for x in cells[y*w:(y+1)*w])
    origin=grid.info.origin
    q=origin.orientation
    yaw=math.atan2(2*(q.w*q.z+q.x*q.y),1-2*(q.y*q.y+q.z*q.z))
    meta=dict(image='map.pgm',mode='trinary',resolution=grid.info.resolution,
              origin=[origin.position.x,origin.position.y,yaw],negate=0,
              occupied_thresh=.65,free_thresh=.25)
    (folder/'map.pgm').write_bytes(f'P5\n{w} {h}\n255\n'.encode()+pixels)
    (folder/'map.yaml').write_text(json.dumps(meta,allow_nan=False,indent=2)+'\n')
    (folder/'occupancy.json').write_text(json.dumps(dict(width=w,height=h,cells=cells))+'\n')
