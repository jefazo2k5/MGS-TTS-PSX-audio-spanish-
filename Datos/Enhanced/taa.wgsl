// Native-resolution temporal resolve. The history is already aligned to the
// output pixel centres. Aurora motion is previous minus current, in pixels,
// without jitter. The spare history alpha records reversed depth.
@group(0) @binding(0) var currentColor: texture_2d<f32>;
@group(0) @binding(1) var currentDepth: texture_2d<f32>;
@group(0) @binding(2) var motion: texture_2d<f32>;
@group(0) @binding(3) var history: texture_2d<f32>;
@group(0) @binding(4) var<uniform> phase: vec4f; // right, down, reset, reserved

@vertex
fn vs_main(@builtin(vertex_index) i: u32) -> @builtin(position) vec4f {
    let v = vec2f(f32((i << 1u) & 2u), f32(i & 2u));
    return vec4f(v * 2.0 - 1.0, 0.0, 1.0);
}

fn toYCoCg(c: vec3f) -> vec3f {
    return vec3f(dot(c,vec3f(0.25,0.5,0.25)),(c.r-c.b)*0.5,c.g*0.5-(c.r+c.b)*0.25);
}
fn toRgb(c: vec3f) -> vec3f {
    return vec3f(c.x+c.y-c.z,c.x+c.z,c.x-c.y-c.z);
}

@fragment
fn fs_main(@builtin(position) at: vec4f) -> @location(0) vec4f {
    let ip = vec2i(at.xy);
    let extent = vec2i(textureDimensions(currentColor));
    let center = textureLoad(currentColor,ip,0).rgb;
    let d = textureLoad(currentDepth,ip,0).r;
    let fresh = vec4f(center,d);
    if (phase.z > 0.5 || !(d > 0.0 && d <= 1.0)) { return fresh; }

    let mv = textureLoad(motion,ip,0).rg;
    let old = vec2f(ip) + mv;
    let speed = length(mv);
    if (!(speed < 100.0 && all(old >= vec2f(0.0)) && all(old <= vec2f(extent - 1)))) {
        return fresh;
    }

    // Reject disoccluded taps individually before interpolating history.
    let low = vec2i(floor(old));
    let frac = fract(old);
    var past = vec3f(0.0);
    var confidence = 0.0;
    for (var y = 0; y <= 1; y++) {
        for (var x = 0; x <= 1; x++) {
            let prev = textureLoad(history,min(low + vec2i(x,y),extent - 1),0);
            let xy = select(vec2f(1.0)-frac,frac,vec2i(x,y)==vec2i(1));
            let dz = abs(prev.a-d) / max(max(d,prev.a),0.00005);
            let w = xy.x * xy.y * (1.0-smoothstep(0.012,0.068,dz));
            past += prev.rgb*w;
            confidence += w;
        }
    }
    if (confidence < 0.02) { return fresh; }
    past = toYCoCg(past/confidence);

    // Reconstruct the present sample at the unjittered output location.
    // Narrow the history range in YCoCg, especially for subpixel highlights.
    var lo = toYCoCg(center);
    var hi = lo;
    var mean = vec3f(0.0);
    var square = vec3f(0.0);
    var total = 0.0;
    var accum = vec3f(0.0);
    for (var y = -1; y <= 1; y++) {
        for (var x = -1; x <= 1; x++) {
            let offset = vec2i(x,y);
            let q = clamp(ip+offset,vec2i(0),extent-1);
            let c = toYCoCg(textureLoad(currentColor,q,0).rgb);
            lo = min(lo,c);
            hi = max(hi,c);
            mean += c;
            square += c*c;
            let delta = vec2f(offset)-phase.xy;
            let w = exp2(-3.8*dot(delta,delta));
            accum += c*w;
            total += w;
        }
    }
    mean /= 9.0;
    let sigma = sqrt(max(square/9.0-mean*mean,vec3f(0.0)));
    let now = accum / max(total,0.001);
    let radius = sigma*1.35+0.002;
    let safePast = clamp(past,max(lo,mean-radius),min(hi,mean+radius));
    let change = abs(now.x-past.x) / max(0.12,max(now.x,past.x));
    let historyWeight = mix(0.88,0.32,smoothstep(0.5,26.0,speed)) *
        confidence * (1.0-0.8*smoothstep(0.09,0.55,change));
    let result = toRgb(mix(now,safePast,historyWeight));
    return vec4f(max(result,vec3f(0.0)),d);
}
