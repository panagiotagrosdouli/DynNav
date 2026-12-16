"""Export the accepted map snapshot without racing a second DDS subscriber."""
import json
import math


def validate_grid(grid):
    """Validate map frame, bounded geometry and a planar unit quaternion."""
    info=grid.info
    w,h=info.width,info.height
    p,q=info.origin.position,info.origin.orientation
    if (grid.header.frame_id!='map' or w<1 or h<1 or w*h>2_000_000
            or len(grid.data)!=w*h or any(x< -1 or x>100 for x in grid.data)
            or not math.isfinite(info.resolution) or info.resolution<=0
            or not all(math.isfinite(v) for v in (p.x,p.y,p.z,q.x,q.y,q.z,q.w))
            or abs(q.x)>1e-6 or abs(q.y)>1e-6 or abs(q.z*q.z+q.w*q.w-1)>1e-5):
        raise ValueError('invalid occupancy grid geometry or frame')
    return math.atan2(2*(q.w*q.z+q.x*q.y), 1-2*(q.y*q.y+q.z*q.z))


def save(grid,folder):
    yaw=validate_grid(grid)
    w,h=grid.info.width,grid.info.height
    cells=list(grid.data)
    def pixel(x):
        return 205 if x<0 else 254 if x<=25 else 0 if x>=65 else 205
    pixels=bytes(pixel(x) for y in reversed(range(h)) for x in cells[y*w:(y+1)*w])
    origin=grid.info.origin
    meta=dict(image='map.pgm',mode='trinary',resolution=grid.info.resolution,
              origin=[origin.position.x,origin.position.y,yaw],negate=0,
              occupied_thresh=.65,free_thresh=.25)
    (folder/'map.pgm').write_bytes(f'P5\n{w} {h}\n255\n'.encode()+pixels)
    (folder/'map.yaml').write_text(json.dumps(meta,allow_nan=False,indent=2)+'\n')
    (folder/'occupancy.json').write_text(json.dumps(dict(width=w,height=h,cells=cells))+'\n')
