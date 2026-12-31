"""Build original opacity fields and engraved sea tiles from numeric map rectangles."""
from pathlib import Path
import json
import struct
import numpy as np

ROOT = Path(__file__).resolve().parents[1]
LAYOUT = 'tools/atlas-regions.json'
OUTPUT = 'RealMapForever/Media/WorldMasks/'
COAST = 'RealMapForever/Media/Coast/'
DETAIL = 'RealMapForever/Media/Detail/'
INDEX = 'RealMapForever/Data/WorldMasks.lua'
ZONES = set(range(1411,1414)) | set(range(1416,1453)) | {2482,2521,2548,2652}
CITIES = set(range(1453,1459))


def smooth(lo,hi,x):
    t = np.clip((x-lo)/(hi-lo),0,1)
    return t*t*(3-2*t)


def grid(w,h):
    return np.meshgrid((np.arange(w)+0.5)/w,(np.arange(h)+0.5)/h)


def margin(x,y):
    return np.minimum(np.minimum(x,1-x),np.minimum(y,1-y))


def field(regions,x,y):
    # Smooth union of elliptical zones of influence. Positive values indicate
    # the protected side. Distances are in percent of local chart space.
    d = None
    for cx,cy,rx,ry in regions:
        assert 0<=cx<=100 and 0<=cy<=100 and 0<rx<=100 and 0<ry<=100
        r = np.sqrt(((x*100-cx)/rx)**2 + ((y*100-cy)/ry)**2)
        f = (1-r)*min(rx,ry)
        if d is None:
            d = f
        else:
            d = np.maximum(d,f) + np.maximum(0.,5.-np.abs(d-f))**2/20.
    # The outermost texels must stay clear, even next to a large region.
    return np.minimum(d,100*margin(x,y)-2.8)


def nearby(a,b):
    space,x,y,w,h = a
    plane,l,t,bw,bh = b
    return space==plane and l<x+w and t<y+h and l+bw>x and t+bh>y


def zone(key,regions,rects,x,y):
    _,left,top,w,h = rects[key]
    own = field(regions[key],x,y)*np.clip(w/3800,.85,1.21)
    rival = np.full(x.shape,-100.)
    for other in sorted(regions):
        if key==other or not nearby(rects[key],rects[other]):
            continue
        _,ax,ay,aw,ah = rects[other]
        u,v = (left-ax+x*w)/aw,(top-ay+y*h)/ah
        # Continue scores past the edge until they can no longer affect
        # a visible texel. A hard cutoff at a neighbor's box makes a line.
        subset = (u>-.25)&(u<1.25)&(v>-.25)&(v<1.25)
        if np.any(subset):
            rival[subset] = np.maximum(rival[subset],field(regions[other],u[subset],v[subset])*np.clip(aw/3800,.85,1.21))
    # Fade unsupported outer margins onto the parent. Use a shared score
    # difference in each overlap, independent of the chosen host or draw order.
    outer = smooth(.003,.032,margin(x,y))*smooth(-11.,0.,own)
    base = outer*smooth(-8.,1.,own-rival)
    core = base*smooth(-1.,6.,own)*smooth(-.5,5.5,own-rival)
    return base,core


def city(regions,x,y):
    return smooth(.004,.046,margin(x,y))*smooth(-6.,.5,field(regions,x,y))


def feather(wide,x,y):
    p = 6 if wide else 4
    radius = (np.abs(2*x-1)**p+np.abs(2*y-1)**p)**(1./p)
    return smooth(.008,.185 if wide else .13,1.-radius)


def soften(data):
    # Smooth only the interior field. The higher-resolution edge controls
    # the shape, the smaller core should never reintroduce jagged steps.
    for axis in [0,1,0,1]:
        data = (np.roll(data,1,axis)+2*data+np.roll(data,-1,axis))*.25
    data[[0,-1],:] = 0
    data[:,[0,-1]] = 0
    return data


def opacity(data):
    return np.rint(np.clip(data,0.,1.)*255).astype(np.uint8)


def tga(alpha):
    # Uncompressed BGRA, lower-left origin. RGB stays white for mask sampling.
    h,w = alpha.shape
    header = struct.pack('<BBBHHBHHHHBB',0,0,2,0,0,0,0,0,w,h,32,8)
    pixels = np.full((h,w,4),255,dtype=np.uint8)
    pixels[:,:,3] = alpha[::-1]
    return header+pixels.tobytes()


def sea_mask(rect,regions):
    # Broad inland exclusions only. The original zone artwork remains on top
    # and supplies each detailed shoreline. Never sample existing artwork.
    u,v = grid(512,512)
    _,left,top,width,height = rect
    # Extend a single repeat beyond the top and bottom. The islands and
    # the tip of Stranglethorn reach the original continent rectangle.
    east,north = left+width*u,-top-height*(v*8-1)/6
    distance = np.full_like(east,1e6)
    for x,y,rx,ry in regions:
        assert min(rx,ry)>0 and left<x<left+width and top<-y<top+height
        radius = ((np.abs(east-x)/rx)**3+(np.abs(north-y)/ry)**3)**(1/3)
        distance = np.minimum(distance,(radius-1)*min(rx,ry))
    # Taper the extra rows back to the world background.
    return opacity(smooth(-300,130,distance)*feather(True,u,v))


def sea_blocks(a):
    # Four subdivisions per repeat axis allow a viewport entirely inland
    # to skip the sea pass. Include the sampler footprint at cell borders.
    h,w = a.shape
    return [''.join('1' if a[max(0,j*h//32-1):(j+1)*h//32+2,
                             max(0,i*w//36-1):(i+1)*w//36+2].any() else '0'
                    for i in range(36)) for j in range(32)]


def coastal_tiles():
    # A periodic field of broken pen strokes over mottled blue-grey paper.
    # The seed, period and palette are fixed. No external inputs.
    n = 1020
    x,y = np.meshgrid(np.arange(n)/n,np.arange(n)/n)
    rng = np.random.Generator(np.random.PCG64(14141415))
    def noise(nx,ny):
        lattice = rng.random((ny,nx))*2-1
        ix,iy = (x*nx).astype(int),(y*ny).astype(int)
        dx,dy = smooth(0,1,x*nx-ix),smooth(0,1,y*ny-iy)
        ix2,iy2 = (ix+1)%nx,(iy+1)%ny
        return ((1-dy)*((1-dx)*lattice[iy,ix]+dx*lattice[iy,ix2])
                + dy*((1-dx)*lattice[iy2,ix]+dx*lattice[iy2,ix2]))
    wash = noise(5,5)*.65+noise(12,12)*.42+noise(34,34)*.24
    grain = noise(77,77)*10+noise(184,184)*9+noise(345,345)*7
    grain += (rng.random((n,n))-.5)*25
    stain = noise(8,9)*.54+noise(23,25)*.4+noise(80,70)*.23
    # Vary stroke width, spacing and length. A finer highlight follows the
    # lower edge of each stroke, with intermittent short counterstrokes.
    phase = 137*y+noise(12,17)*.52+noise(32,51)*.28+noise(91,86)*.077
    phase += (rng.random((n,n))-.5)*.064
    strength = noise(52,206)*.68+noise(120,230)*.6+noise(8,12)*.36
    pen = .146+.068*noise(21,201)
    line = 1-smooth(pen-.07,pen+.04,np.abs((phase+.5)%1-.5))
    glint = 1-smooth(.015,.14,np.abs((phase+.28)%1-.5))
    broken = 1-smooth(.01,.115,np.abs(phase%1-.5))
    ink = (line*.85-glint*.34)*smooth(-.32,.19,strength)
    ink += broken*.55*smooth(.12,.72,noise(54,282))
    shade = grain*.86+wash*17
    rgb = np.stack([142+shade+stain*17-47*ink,
                    151+shade+stain*6-61*ink,
                    134+shade-stain*6-65*ink],axis=2)
    # Two texels of wrap at every edge for clamped, clipped tiles.
    bgr = np.pad(np.rint(np.clip(rgb,0,255)).astype(np.uint8)[::-1,:,::-1],
                 ((2,2),(2,2),(0,0)),mode='wrap')
    bgra = np.full((1024,1024,4),255,dtype=np.uint8)
    bgra[:,:,:3] = bgr
    water = struct.pack('<BBBHHBHHHHBB',0,0,2,0,0,0,0,0,1024,1024,32,8)+bgra.tobytes()
    # Leave uncharted space unmarked. A matching paper wash hides enlarged
    # title fragments without creating roads, hills or new map information.
    mottling = noise(14,12)*.50 + noise(46,36)*.32 + noise(95,71)*.22
    light = grain*.94 + wash*21 + mottling*35
    paper = np.stack([164+light+stain*7,113+light,54+light*.72-stain*5],axis=2)
    u,v = grid(1024,512)
    radius = (np.abs(2*u-1)**6+np.abs(2*v-1)**6)**(1/6)
    shade = np.empty((512,1024,4),dtype=np.uint8)
    shade[1:-1,2:-2,:3] = np.rint(np.clip(paper[::2,:,::-1],0,255)).astype(np.uint8)
    shade[:,:,3] = opacity(1-smooth(.66,.99,radius))
    shade[[0,-1],:,:3] = 0
    shade[:,[0,1,-2,-1],:3] = 0
    vellum = struct.pack('<BBBHHBHHHHBB',0,0,2,0,0,0,0,0,1024,512,32,8)+shade[::-1].tobytes()
    return water,vellum


def build():
    data = json.loads((ROOT/LAYOUT).read_bytes())
    zones = {int(k):v for k,v in data['zones'].items()}
    cities = {int(k):v for k,v in data['cities'].items()}
    assert data['schema']==1 and set(zones)==ZONES and set(cities)==CITIES
    banners = {int(k):v for k,v in data['parentBanners'].items()}
    coasts = {int(k):v for k,v in data['westCoast'].items()}
    margins = {int(k):v for k,v in data['seaMargins'].items()}
    capes = {int(k):v for k,v in data['capeFade'].items()}
    assert (banners.keys() | coasts.keys() | margins.keys() | capes.keys()) <= ZONES
    rects = {int(k): tuple(v) for k,v in data['rects'].items()}
    assert ZONES|CITIES <= rects.keys()
    x,y = grid(512,512)
    results = {}
    interiors = np.zeros((1024,1024),dtype=np.uint8)
    cells = {}
    lua = ['-- RealMap geometric blends. Rebuild with tools/build-world-masks.py.',
           'local _,R=...', 'R.WorldMasks={']
    for key in sorted(ZONES|CITIES):
        if key in zones:
            outer,protected = zone(key,zones,rects,x,y)
            # Let the coastline recede on either side of the harbor while
            # keeping the piers inside the fully visible part of the map.
            if key in coasts:
                center,near,far = coasts[key]
                assert 0 < near < far < 100 and 0 < center < 100
                inset = near+(far-near)*smooth(3,19,np.abs(100*y-center))
                coast = smooth(0,inset,x*100)
                outer *= coast
                protected *= coast
            # Keep torn frame edges and partial lettering from crossing
            # the transition from local parchment to offshore water.
            for side,(lo,hi) in margins.get(key,{}).items():
                assert 0 < lo < hi < 100
                axis = {'north':y, 'south':1-y, 'east':1-x}[side]
                fade = smooth(lo,hi,axis*100)
                outer *= fade
                protected *= fade
            if key in capes:
                cx,cy,rx,ry = capes[key]
                # Fade around the peninsula instead of cutting off its islands.
                radius = np.hypot((x*100-cx)/rx,(y*100-cy)/ry)
                fade = 1-smooth(cy-22,cy-6,y*100)*smooth(.77,1.04,radius)
                outer *= fade
                protected *= fade
            # Some parent zones print a second, oversized capital name.
            # Fade both passes around that type, without moving the city plan.
            if key in banners:
                cx,cy,rx,ry = banners[key]
                assert 0 < rx < cx < 100-rx and 0 < ry < cy < 100-ry
                radius = np.hypot((x*100-cx)/rx,(y*100-cy)/ry)
                weight = smooth(.78,1.65,radius)
                outer *= weight
                protected *= weight
            assert (protected<=outer).all()
            results['MapTerritory_'+str(key)] = opacity(outer)
            # Box filter the interior field to half resolution in each axis.
            results['MapCore_'+str(key)] = opacity(soften(protected.reshape(256,2,256,2).mean(axis=(1,3))))
            inset = ''
            if key in banners:
                # A small terrain patch can back the cleared title without
                # exposing enlarged, low resolution continent lettering.
                bounds = (cx-rx-4,cy-ry-4,cx+rx+4,cy+ry+4)
                assert all(0 < edge < 100 for edge in bounds)
                inset = ',backing={'+','.join('%g'%(k/100) for k in bounds)+'}'
            lua.append(' [%d]={MapCore=true,MapTerritory=true%s},'%(key,inset))
        else:
            results['MapCityMask_'+str(key)] = opacity(city(cities[key],x,y))
            lua.append(' [%d]={MapCityMask=true},'%key)
        # Allow fine sampling strictly inside fully opaque chart regions.
        # A zero border and one-cell erosion keep bilinear taps off the fade.
        a = results[('MapCore_' if key in zones else 'MapCityMask_')+str(key)]
        k = a.shape[0]//128
        solid = a.reshape(128,k,128,k).min(axis=(1,3))==255
        inside = np.logical_and.reduce([np.roll(solid,(j,i),(0,1))
            for j in (-1,0,1) for i in (-1,0,1)])
        slot = len(cells)
        cells[key] = slot
        l,t = (slot%8)*128,(slot//8)*128
        interiors[t:t+128,l:l+128] = inside.astype(np.uint8)*255
    for wide in (True,False):
        results['MapFeather'+('Wide' if wide else 'Round')] = opacity(feather(wide,x,y))
    lua.append('}')
    pairs = [(i,j) for i in sorted(zones) for j in sorted(zones)
             if i<j and nearby(rects[i],rects[j])]
    assert len(pairs)==106
    inland = {int(k):v for k,v in data['inland'].items()}
    assert set(inland)=={1414,1415}
    water,paper = coastal_tiles()
    coast = {COAST+'Water.tga':water,COAST+'Paper.tga':paper}
    lua.append('R.SeaBlocks={')
    for key in sorted(inland):
        a = sea_mask(rects[key],inland[key])
        coast[COAST+'MapSea_'+str(key)+'.tga'] = tga(a)
        lua.append(' [%d]={%s},' % (key,','.join(json.dumps(row) for row in sea_blocks(a))))
    lua.append('}')
    lua.append('R.DetailCells={'+','.join('[%d]=%d'%p for p in cells.items())+'}')
    # One periodic kernel in source texel space. Center samples add contrast.
    # Smooth the transition to the native linear filter at texel boundaries.
    u,v = grid(128,128)
    phase = np.abs(np.sin(4*np.pi*u)*np.sin(4*np.pi*v))
    phase[margin((u*4)%1,(v*4)%1)<.02] = 0
    fine = {DETAIL+'Kernel.tga':tga(opacity(phase)),
            DETAIL+'Interior.tga':tga(interiors)}
    return results,('\n'.join(lua)+'\n').encode(),rects,pairs,coast,fine


def generated():
    fields,lua,rects,pairs,coast,fine = build()
    assert len(fields)==96
    outputs = {INDEX:lua}
    for name,a in sorted(fields.items()):
        assert a.max()==255 and a.min()==0 and np.count_nonzero(a>=128)>a.size*.02,name
        assert not (a[0].any() or a[-1].any() or a[:,0].any() or a[:,-1].any()),name
        assert len(np.unique(a))>75,name
        path = OUTPUT+name+'.tga'
        blob = tga(a)
        outputs[path] = blob
    outputs.update(coast)
    outputs.update(fine)
    return outputs
