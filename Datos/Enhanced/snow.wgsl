// Instanced flakes in a moving world-space volume. Distances are millimetres.
struct Snow {
    view: mat4x4f,
    origin: vec4f,
    proj: vec4f,
    shift: vec4f,
    screen: vec4f,
}
@group(0) @binding(0) var<uniform> snow: Snow;
struct Flake {
    @builtin(position) clip: vec4f,
    @location(0) uv: vec2f,
    @location(1) opacity: f32,
}
fn noise(k: u32) -> f32 {
    var v = (k ^ 174231u) * 2246822519u;
    v = (v ^ (v >> 13u)) * 3266489917u;
    return f32(v ^ (v >> 16u)) / 4294967296.0;
}
@vertex
fn vs_main(@builtin(vertex_index) vertex:u32, @builtin(instance_index) index:u32) -> Flake {
    let k = index * 5u;
    let seed = vec3f(noise(k), noise(k+1u), noise(k+2u));
    let rate = noise(k+3u);
    let time = snow.origin.w;
    let phase = time * (0.8 + rate) + seed.y * 6.2831853;
    let wind = vec3f(460.0*time + 230.0*sin(phase), -time*(525.0+rate*490.0), 125.0*cos(phase));
    let span = 22000.0;
    let delta = span * (fract(seed + (wind-snow.origin.xyz)/span + 0.5) - 0.5);
    let v = snow.view * vec4f(snow.origin.xyz + delta, 1.0);
    let z = max(-v.z,1.0);
    let radius = length(delta);
    let fade = smoothstep(450.0,1700.0,z)*(1.0-smoothstep(7800.0,10900.0,radius));
    let uv = array<vec2f,6>(vec2f(-1,-1),vec2f(1,-1),vec2f(-1,1),
                             vec2f(-1,1),vec2f(1,-1),vec2f(1,1))[vertex];
    let size = max(vec2f(0.004), abs(snow.proj.xy)*(9.0+13.0*noise(k+4u))/z);
    let xy = snow.proj.xy * v.xy/z - snow.shift.xy + size * vec2f(uv.x-0.24*uv.y,uv.y*1.35);
    let ndc = 2.0*(snow.screen.xy + vec2f(1,-1)*xy*snow.screen.zw) - 1.0;
    let d = snow.proj.z - snow.proj.w/z;
    let depth = select(1.0-d,d,snow.shift.z>0.5);
    return Flake(vec4f(ndc.x,-ndc.y,depth,1.0),uv,fade*snow.shift.w*(0.36+0.58*rate));
}
@fragment
fn fs_main(in:Flake) -> @location(0) vec4f {
    let amount = in.opacity * (1.0-smoothstep(0.04,1.0,dot(in.uv,in.uv)));
    return vec4f(0.86,0.935,1.0,amount);
}
