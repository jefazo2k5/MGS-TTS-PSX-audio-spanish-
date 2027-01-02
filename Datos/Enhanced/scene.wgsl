// MGS Luces 03.1 - secantes de profundidad, tres escalas
struct Scene {
proj: vec4f,
vp: vec4f,
mode: vec4f,
fx: vec4f,
extra: vec4f,
shift: vec4f,
post: vec4f,
lighting: vec4f,
finish: vec4f,
}
@group(0) @binding(0) var sceneColor: texture_2d<f32>;
@group(0) @binding(1) var sceneDepth: texture_2d<f32>;
@group(0) @binding(2) var sceneNormal: texture_2d<f32>;
@group(0) @binding(3) var<uniform> u: Scene;
@vertex
fn vs_main(@builtin(vertex_index) i: u32) -> @builtin(position) vec4f {
let v = vec2f(f32((i << 1u) & 2u), f32(i & 2u));
return vec4f(v * 2.0 - 1.0, 0.0, 1.0);
}
fn safeUnit(v: vec3f) -> vec3f {
return v * inverseSqrt(max(1e-12, dot(v,v)));
}
fn inScene(p: vec2f) -> bool {
return all(p >= vec2f(0.0)) && all(p < vec2f(textureDimensions(sceneDepth)))
&& all(abs(p - u.vp.xy) < u.vp.zw);
}
fn distanceAt(pixel: vec2i) -> f32 {
let raw = textureLoad(sceneDepth, pixel, 0).r;
let d = select(1.0 - raw, raw, u.mode.x > 0.5);
let divisor = u.proj.z - d;
if (!(d > 0.0 && d <= 1.0 && abs(divisor) > 1e-9)) { return 0.0; }
let z = u.proj.w / divisor;
return select(0.0, z, z > 0.01 && z < 500000.0);
}
fn unproject(px: vec2f, z: f32) -> vec3f {
let ndc = (px - u.vp.xy) * vec2f(1.0, -1.0) / u.vp.zw;
return vec3f((ndc + u.shift.xy) * z / u.proj.xy, -z);
}
fn project(p: vec3f) -> vec2f {
let ndc = p.xy * u.proj.xy / (-p.z) - u.shift.xy;
return u.vp.xy + u.vp.zw * vec2f(1.0, -1.0) * ndc;
}
fn sideVector(ip:vec2i, delta:vec2i, p:vec3f, span:f32) -> vec4f {
let ij = ip+delta;
let px = vec2f(ij)+0.5;
if (!inScene(px)) {return vec4f(0.0);}
let z = distanceAt(ij);
if (z <= 0.0) {return vec4f(0.0);}
let edge = abs(z+p.z);
let stop = min(125.0,12.0-0.045*p.z);
let valid = (1.0-smoothstep(1.0+0.93*span, 3.0+2.35*span, edge))*(1.0-smoothstep(0.66*stop,stop,edge));
return vec4f((unproject(px,z)-p)*(valid/max(span,0.001)),valid);
}
fn tangentPair(ip:vec2i, step:vec2i, p:vec3f) -> vec4f {
let span = length(vec2f(step) * (-p.z) / (u.vp.zw*u.proj.xy));
let a = sideVector(ip,step,p,span);
let b = sideVector(ip,-step,p,span);
return vec4f((a.xyz-b.xyz)/max(a.w+b.w,0.0001),0.5*(a.w+b.w));
}
fn plane(ip:vec2i, axis:vec2i, p:vec3f, eye:vec3f) -> vec4f {
let h = tangentPair(ip,axis,p);
let v = tangentPair(ip,vec2i(-axis.y,axis.x),p);
var n = safeUnit(cross(v.xyz,h.xyz));
if (dot(n,eye) < 0.0) {n = -n;}
let w = min(v.w,h.w)*smoothstep(0.05,0.32,dot(n,eye));
return vec4f(n*w,w);
}
fn surfaceNormal(ip:vec2i, p:vec3f, view:vec3f) -> vec3f {
let pixelsPerMM = u.vp.w*abs(u.proj.y)/max(1.0,-p.z);
let radius = clamp(120.0*pixelsPerMM,11.0,max(11.0,0.064*u.vp.w));
let inner = max(1,i32(round(radius*0.42)));
let diag = max(2,i32(round(radius*0.57)));
let outer = i32(round(radius));
let a = plane(ip,vec2i(inner,0),p,view);
let b = plane(ip,vec2i(diag,diag),p,view);
let c = plane(ip,vec2i(outer,0),p,view);
let mean = a*0.22+b*0.40+c*0.38;
var n = safeUnit(view*(0.13+0.9*max(0.0,0.35-mean.w))+mean.xyz);
if (u.mode.y>0.5) {
let v = textureLoad(sceneNormal,ip,0);
let raw = v.xyz*2.0-1.0;
if (v.a>0.2 && abs(dot(raw,raw)-1.0)<0.25) {
var mesh = safeUnit(raw);
if (dot(mesh,view)<0.0) {mesh = -mesh;}
let tapDistance = max(2,i32(round(radius*0.48)));
var sum = mesh;
let dirs = array<vec2i,8>(vec2i(-1,0),vec2i(1,0),vec2i(0,-1),vec2i(0,1),
vec2i(-1,-1),vec2i(1,-1),vec2i(-1,1),vec2i(1,1));
for (var j=0; j<8; j++) {
let coord = ip+dirs[j]*select(tapDistance,inner,j>3);
if (!inScene(vec2f(coord)+0.5)) { continue; }
let otherZ = distanceAt(coord);
let tap = textureLoad(sceneNormal,coord,0);
let nn = tap.xyz*2.0-1.0;
let nz = abs(otherZ+p.z);
let stop = min(85.0,5.0-0.036*p.z);
if (otherZ<=0.0 || nz>=stop || abs(tap.a-v.a)>0.1 || abs(dot(nn,nn)-1.0)>=0.25) {continue;}
let signN = select(1.0,-1.0,dot(nn,view)<0.0);
let q = safeUnit(nn)*signN;
sum += q*(1.0-smoothstep(0.50*stop,stop,nz))*smoothstep(0.35,0.78,dot(q,mesh));
}
mesh = safeUnit(sum);
let trust = 0.97*smoothstep(0.42,0.90,dot(mesh,n));
n = safeUnit(mix(n,mesh,trust));
}
}
return n;
}
fn ambient(ip: vec2i, p: vec3f, n: vec3f, focal: f32) -> f32 {
let high = u.mode.z > 1.5;
let count = select(3,5,high);
let steps = select(3,4,high);
let radius = 520.0;
let pixels = clamp(radius * focal / (-p.z), 3.0, min(112.0,u.vp.w*0.17+4.0));
let offset = vec2f(ip) + 0.5;
var sum = 0.0;
for (var i = 0; i < count; i++) {
let phi = 3.14159265 * (f32(i) + 0.17) / f32(count);
let axis = vec2f(cos(phi), sin(phi));
for (var side = -1; side <= 1; side += 2) {
var horizon = 0.0;
for (var j = 1; j <= steps; j++) {
let t = f32(j) / f32(steps);
let tap = offset + round(axis * f32(side) * (1.0 + (pixels-1.0)*t*t));
if (!inScene(tap)) { break; }
let z = distanceAt(vec2i(tap));
if (z <= 0.0) { continue; }
let delta = unproject(tap,z)-p;
let r2 = max(dot(delta,delta),0.0001);
let facing = (dot(delta,n)-2.5) * inverseSqrt(r2);
let elevation = max(0.0,facing-0.1)*smoothstep(0.105,0.39,facing);
horizon = max(horizon, elevation * max(0.0,1.0-r2/(radius*radius)));
}
sum += horizon * (1.45-0.45*horizon);
}
}
return clamp(sum / (2.0*f32(count)), 0.0, 1.0);
}
fn contacts(p: vec3f, n: vec3f, l: vec3f, bias: f32) -> f32 {
let steps = select(6,10,u.mode.z>1.5);
var coverage = 0.0;
for (var i = 1; i <= steps; i++) {
let t = f32(i)/f32(steps);
let q = p + n*bias + l*(420.0*t*t + bias);
if (q.z >= -1.0) { break; }
let tap = project(q);
if (!inScene(tap)) { break; }
let z = distanceAt(vec2i(tap));
if (z <= 0.0) { continue; }
let gap = -q.z - z;
let width = 26.0 + 75.0*t + bias;
let block = smoothstep(0.0, bias+4.0,gap) * (1.0-smoothstep(width,2.0*width,gap));
coverage = max(coverage, block * (1.0-t*t));
}
return coverage * smoothstep(0.13,0.52,dot(n,l));
}
fn edgeWeight(px: vec2f) -> f32 {
let size = vec2f(textureDimensions(sceneColor));
let margin = min(min(px, size-px), u.vp.zw-abs(px-u.vp.xy));
return smoothstep(0.0,0.09,min(margin.x/u.vp.z,margin.y/u.vp.w));
}
fn reflection(p: vec3f, n: vec3f, eye: vec3f, bias: f32) -> vec4f {
let dir = reflect(-eye,n);
let steps = select(10,18,u.mode.z>1.5);
let origin = p + n * (bias+4.0);
let reach = min(6200.0, -p.z*1.35);
var before = 0.0;
var hadAir = false;
for (var i = 1; i <= steps; i++) {
let t = f32(i)/f32(steps);
let travel = reach * t * (0.25 + 0.75*t);
let q = origin + dir*travel;
if (q.z > -5.0) { break; }
let tap = project(q);
if (!inScene(tap)) { break; }
let z = distanceAt(vec2i(tap));
if (z <= 0.0) { hadAir = false; continue; }
if (-q.z < z) { before = travel; hadAir = true; continue; }
if (!hadAir) { continue; }
var end = travel;
for (var k = 0; k < 4; k++) {
let mid = 0.5*(before+end);
let hit = origin + dir*mid;
let sampleZ = distanceAt(vec2i(project(hit)));
if (sampleZ <= 0.0) { return vec4f(0.0); }
if (-hit.z < sampleZ) { before = mid; }
else { end = mid; }
}
let hit = origin + dir*end;
let at = project(hit);
let delta = -hit.z - distanceAt(vec2i(at));
let thickness = clamp(0.012 * (-hit.z), 25.0, 120.0);
let confidence = (1.0-smoothstep(0.0,thickness,abs(delta))) *
(1.0-smoothstep(0.5,1.0,t)) * edgeWeight(at) * smoothstep(22.0,110.0,end);
return vec4f(textureLoad(sceneColor,vec2i(at),0).rgb,confidence);
}
return vec4f(0.0);
}
fn ggx(n: vec3f, v: vec3f, l: vec3f, rough: f32) -> f32 {
let h = safeUnit(l+v);
let nv = clamp(dot(n,v),0.001,1.0);
let nl = clamp(dot(n,l),0.0,1.0);
let nh = clamp(dot(n,h),0.0,1.0);
let vh = clamp(dot(v,h),0.0,1.0);
let alpha2 = rough*rough*rough*rough;
let denom = nh*nh*(alpha2-1.0)+1.0;
let dist = alpha2 / (3.14159265*denom*denom);
let k = (rough+1.0)*(rough+1.0)*0.125;
let vis = 0.25 / ((nv*(1.0-k)+k)*(nl*(1.0-k)+k));
let fresnel = 0.04+0.96*pow(1.0-vh,5.0);
return min(0.24,dist*vis*fresnel*nl);
}
fn luminance(c:vec3f) -> f32 {
return dot(c,vec3f(0.2126,0.7152,0.0722));
}
fn neighbour(p:vec2i, fallback:vec3f) -> vec3f {
if (!inScene(vec2f(p)+0.5)) {return fallback;}
return textureLoad(sceneColor,p,0).rgb;
}
fn reconstruction(ip:vec2i, c:vec3f) -> vec3f {
if (u.post.y <= 0.0 && u.post.z <= 0.0) {return c;}
let x = vec2i(1,0);
let y = vec2i(0,1);
let a = neighbour(ip-x,c);
let b = neighbour(ip+x,c);
let d = neighbour(ip-y,c);
let e = neighbour(ip+y,c);
let average = 0.25 * (a+b+d+e);
let lo = min(c,min(min(a,b),min(d,e)));
let hi = max(c,max(max(a,b),max(d,e)));
let contrast = luminance(hi-lo);
let gradient = abs(vec2f(luminance(a-b),luminance(d-e)));
let diagonal = min(gradient.x,gradient.y) / max(0.01,max(gradient.x,gradient.y));
let edge = smoothstep(0.045,0.21,contrast)*smoothstep(0.10,0.75,diagonal);
let aa = mix(c,average,edge*u.post.z*0.68);
let strength = u.post.y*(1.0-edge)*(1.0-smoothstep(0.09,0.43,contrast));
let detail = clamp((c-average)*strength,vec3f(-0.027),vec3f(0.027));
return clamp(aa+detail,max(vec3f(0.0),lo-0.007),hi+0.007);
}
fn lightSpill(ip:vec2i, c:vec3f) -> vec3f {
if (u.post.x <= 0.0 || luminance(c)>0.88) { return vec3f(0.0); }
let step = max(1.0, u.vp.w/400.0);
let taps = array<vec2f,12>(
vec2f(1,0),vec2f(0,1),vec2f(-1,0),vec2f(0,-1),
vec2f(2,2),vec2f(2,-2),vec2f(-2,2),vec2f(-2,-2),
vec2f(5,0),vec2f(0,5),vec2f(-5,0),vec2f(0,-5));
var sum = vec3f(0.0);
for (var i=0; i<12; i++) {
let q = ip+vec2i(round(taps[i]*step));
let v = neighbour(q,vec3f(0.0));
let w = select(select(0.15,0.075,i>=4),0.025,i>=8);
sum += min(v,vec3f(2.0)) * (w*smoothstep(0.74,0.94,luminance(v)));
}
return sum*(u.post.x*0.42*(1.0-smoothstep(0.46,0.88,luminance(c))));
}
fn colorBounce(ip:vec2i, p:vec3f, n:vec3f, focal:f32) -> vec3f {
let count = select(8,16,u.mode.z>1.5);
let radius = clamp(2350.0*focal/(-p.z), 5.0, max(8.0, u.vp.w*0.52));
let base = vec2f(ip)+0.5;
var accum = vec3f(0.0);
var total = 0.0;
for (var i=0; i<count; i++) {
let angle = f32(i)*2.39996323;
let r = (f32(i)+0.75)/f32(count);
let at = base + round(vec2f(cos(angle),sin(angle))*(2.0+radius*r));
if (!inScene(at)) { continue; }
let z = distanceAt(vec2i(at));
if (z <= 0.0) { continue; }
let delta = unproject(at,z)-p;
let len2 = max(4.0,dot(delta,delta));
let facing = max(0.0,dot(n,delta)*inverseSqrt(len2)-0.055);
let w = facing * max(0.0,1.0-len2/9000000.0);
if (w < 0.002) { continue; }
let sampleColor = clamp(textureLoad(sceneColor,vec2i(at),0).rgb,vec3f(0.0),vec3f(1.0));
accum += w*sampleColor*sampleColor;
total += w;
}
return accum/(total+0.12*f32(count));
}
fn modelLight(base:vec3f, n:vec3f, eye:vec3f, light:vec3f, indirect:vec3f,
mid:f32, fade:f32, ao:f32, shadow:f32, metal:bool, fabric:bool) -> vec3f {
let w = u.lighting;
let coverage = mid * (0.32+0.68*fade);
let nl = clamp(dot(n,light),-1.0,1.0);
let wrap = clamp((nl+0.38)/1.38,0.0,1.0);
let direct = (wrap-0.62)*0.47;
let localShadow = (1.0-0.65*shadow*u.fx.y)*(1.0-0.5*ao*u.fx.x);
let gain = 1.0+coverage*w.x*direct*select(1.0,0.65,metal);
let top = clamp(0.5+0.5*n.y,0.0,1.0);
let sky = mix(vec3f(0.068,0.036,0.02),vec3f(0.025,0.094,0.165),top*top);
let carrier = clamp(base,vec3f(0.0),vec3f(1.0));
let hemisphere = 0.74*w.y*(sky*(carrier+0.32) - vec3f(0.049,0.048,0.044)*carrier);
let rimDirection = clamp(dot(n,safeUnit(vec3f(0.75,0.7,-0.15)))*0.6+0.46,0.0,1.0);
let grazing = 1.0-clamp(dot(eye,n),0.0,1.0);
let rim = vec3f(0.078,0.121,0.166)*w.z*rimDirection*pow(grazing,2.1)*select(1.0,0.45,fabric);
let bounce = indirect*(carrier+vec3f(0.12))*w.w*0.72;
return base*gain + coverage*(hemisphere+rim+bounce)*localShadow;
}
fn grade(c:vec3f, mid:f32) -> vec3f {
if (u.finish.x == 0.0 && u.finish.y == 0.0) { return c; }
let y = luminance(c);
let sat = (c-vec3f(y))*(0.39*u.finish.y*mid);
let bend = (y-0.38)*(1.0-abs(2.0*clamp(y,0.0,1.0)-1.0))*0.37*u.finish.x;
let adjusted = c + sat + vec3f(bend*mid);
return max(vec3f(0.0),adjusted);
}
fn limitHighlights(value:vec3f, original:vec3f) -> vec3f {
if (!any(u.lighting > vec4f(0.0)) && !any(u.finish.xyz>vec3f(0.0))) {return value;}
let v = max(value,vec3f(0.0));
let peak = max(v.r,max(v.g,v.b));
let sourcePeak = max(original.r,max(original.g,original.b));
let knee = max(0.855,sourcePeak);
if (peak<=knee || sourcePeak>1.0) {return v;}
let extra = peak-knee;
let room = max(0.0,1.0-knee);
return v * ((knee+room*extra/(room+extra))/peak);
}
@fragment
fn fs_main(@builtin(position) fc: vec4f) -> @location(0) vec4f {
let ip = vec2i(fc.xy);
let src = textureLoad(sceneColor,ip,0);
if (!inScene(fc.xy) || any(abs(u.proj.xy) < vec2f(0.0001))) { return src; }
if (u.finish.w>0.5 && fc.x < u.vp.x) { return src; }
let z = distanceAt(ip);
if (z <= 0.0) { return src; }
let p = unproject(fc.xy,z);
let eye = safeUnit(-p);
let n = surfaceNormal(ip,p,eye);
let debug = i32(u.extra.y+0.5);
if (debug == 2) { return vec4f(n*0.5+0.5,src.a); }
if (debug == 4) { return vec4f(vec3f(z/(z+6000.0)),src.a); }
let focal = max(1.0,u.vp.w*abs(u.proj.y));
let bias = clamp(1.9*z/focal,2.0,30.0);
let fade = 1.0-smoothstep(15000.0,34000.0,z);
var ao = 0.0;
if ((u.fx.x > 0.0 || debug == 1) && fade > 0.0) { ao = ambient(ip,p,n,focal)*fade; }
if (debug == 1) { return vec4f(vec3f(1.0-ao),src.a); }
let fill = safeUnit(vec3f(-1800.0,2800.0,-900.0)-p);
let lamp = safeUnit(vec3f(u.extra.zw,u.shift.z)-p);
let light = safeUnit(mix(fill,lamp,clamp(u.shift.w,0.0,1.0)*0.82));
var shade = 0.0;
if (u.fx.y > 0.0 && fade > 0.0 && dot(n,light)>0.04) {
shade = fade * contacts(p,n,light,bias);
}
var surface = 0;
if (u.mode.y > 0.5) { surface = i32(round(textureLoad(sceneNormal,ip,0).a*3.0)); }
let fabric = surface == 1;
let metal = surface == 2;
if (debug == 5) {
return vec4f(select(select(vec3f(0.10),vec3f(0.13,0.65,0.97),fabric),
vec3f(1.0,0.59,0.15),metal),src.a);
}
let lum = dot(src.rgb,vec3f(0.2126,0.7152,0.0722));
let chroma = max(src.r,max(src.g,src.b))-min(src.r,min(src.g,src.b));
let neutral = 1.0-smoothstep(0.04,0.25,chroma);
let mid = smoothstep(0.015,0.16,lum) * (1.0-smoothstep(0.72,0.97,lum));
let wet = select(u.finish.z * smoothstep(0.40,0.90,n.y) * mid * neutral * fade,0.0,fabric);
let rough = mix(select(select(mix(0.80,0.34,neutral*mid),0.92,fabric),0.28,metal),0.23,wet);
let reflectivity = select(select(neutral,0.0,fabric),1.0,metal);
let grazing = 1.0-clamp(dot(eye,n),0.0,1.0);
let mask = mid*reflectivity*fade*max(wet*0.84,smoothstep(0.01,0.55,grazing));
var reflected = vec4f(0.0);
if ((u.fx.z>0.0 || debug==3) && mask>0.015) { reflected = reflection(p,n,eye,bias); }
if (debug == 3) { return vec4f(reflected.rgb*reflected.a*mask,src.a); }
let attenuation = 1.0/(1.0+dot(p,p)*0.000000008);
let highlight = ggx(n,eye,light,rough) * (1.0-0.8*shade*u.fx.y);
let lighting = mid * attenuation * select(0.14+0.86*reflectivity,1.35,metal) * highlight;
let protect = 0.58+0.42*smoothstep(0.035,0.25,lum);
let scene = reconstruction(ip,src.rgb) * (1.0 - 0.54*protect*u.fx.x*ao) * (1.0 - 0.22*protect*u.fx.y*shade);
var indirect = vec3f(0.0);
if ((u.lighting.w>0.0 || debug==6) && fade>0.0) {
indirect = colorBounce(ip,p,n,focal)*fade;
}
if (debug==6) { return vec4f(indirect*3.0,src.a); }
let modeled = modelLight(scene,n,eye,light,indirect,mid,fade,ao,shade,metal,fabric);
if (debug==7) { return vec4f(vec3f(0.5)+2.0*(modeled-scene),src.a); }
let tint = select(vec3f(0.9,0.94,1.0),mix(vec3f(0.7),src.rgb,0.65),metal);
let glossy = modeled + tint * (lighting * u.fx.w) * (1.0+wet*0.72);
let sheen = wet * u.fx.w * pow(1.0-clamp(dot(eye,n),0.0,1.0),2.0);
let weight = u.fx.z * mask * reflected.a * min(0.81,select(0.10,0.36,metal)+0.29*grazing*grazing+0.39*wet);
let lit = mix(glossy,reflected.rgb,weight)+lightSpill(ip,src.rgb)+vec3f(0.105,0.15,0.195)*sheen;
let mist = 0.095*u.extra.x*smoothstep(4000.0,31500.0,z)*smoothstep(0.005,0.10,lum);
return vec4f(limitHighlights(mix(grade(lit,mid),vec3f(0.40,0.465,0.54),mist),src.rgb),src.a);
}
