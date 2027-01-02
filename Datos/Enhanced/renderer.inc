// Included inside rt::gfx's unnamed namespace. GPU handles remain on the replay
// thread except for recorded, retained snapshots and per-frame uniform ranges.
namespace enhanced {
struct Options {
    int quality = 0, debug = 0;
    float ao = .55f, shadow = .4f, reflection = 0.f, highlight = .32f;
    float haze = .12f, light = .6f, flakes = 0.f;
    float bloom = 0.f, sharp = 0.f, aa = 0.f;
    float diffuse = 0.f, ambient = 0.f, rim = 0.f, bounce = 0.f;
    float contrast = 0.f, saturation = 0.f, wet = 0.f;
    bool split = false;
    bool normals = true, taa = false;
};
Options loadOptions() {
    Options o;
    const char* mode = std::getenv("MGS_GRAPHICS");
    if (mode && std::strcmp(mode, "1") == 0) o.quality = 1;
    if (mode && std::strcmp(mode, "2") == 0) o.quality = 2;
    if (!o.quality) return o;
    std::ifstream input("MGS_Graficos.ini");
    bool active = false;
    for (std::string line; std::getline(input, line);) {
        const auto comment = line.find_first_of("#;");
        if (comment != std::string::npos) line.resize(comment);
        std::erase_if(line, [](char c){ return c == ' ' || c == '\t' || c == '\r'; });
        if (line.empty()) continue;
        if (line[0] == '[') {
            active = (line == (o.quality == 1 ? "[Mejorado]" : "[Experimental]"));
            continue;
        }
        const auto eq = line.find('=');
        if (!active || eq == std::string::npos) continue;
        const auto key = line.substr(0, eq);
        const char* src = line.c_str() + eq + 1;
        char* end = nullptr;
        const float raw = std::strtof(src, &end);
        if (end == src || *end || !std::isfinite(raw)) continue;
        const float v = std::clamp(raw, 0.f, 1.f);
        if (key == "Oclusion") o.ao = v;
        if (key == "Sombras") o.shadow = v;
        if (key == "Reflejos") o.reflection = v;
        if (key == "Brillo") o.highlight = v;
        if (key == "Resplandor") o.bloom = v;
        if (key == "Nitidez") o.sharp = v;
        if (key == "Suavizado") o.aa = v;
        if (key == "Niebla") o.haze = v;
        if (key == "LucesGX") o.light = v;
        if (key == "Nieve") o.flakes = v;
        if (key == "Normales") o.normals = v >= .5f;
        if (key == "TAA") o.taa = v >= .5f;
        if (key == "LuzDifusa") o.diffuse = v;
        if (key == "LuzAmbiente") o.ambient = v;
        if (key == "Contraluz") o.rim = v;
        if (key == "Rebote") o.bounce = v;
        if (key == "Contraste") o.contrast = v;
        if (key == "Saturacion") o.saturation = v;
        if (key == "Humedad") o.wet = v;
        if (key == "Comparar") o.split = v >= .5f;
        if (key == "Diagnostico") o.debug = int(std::clamp(raw, 0.f, 7.f));
    }
    logf("gfx","Rebuild Luces 03.1 diffuse=%.2f fill=%.2f rim=%.2f bounce=%.2f wet=%.2f split=%d",
         o.diffuse,o.ambient,o.rim,o.bounce,o.wet,int(o.split));
    logf("gfx", "Rebuild GFX mode=%d AO=%.2f contacts=%.2f SSR=%.2f GGX=%.2f fog=%.2f snow=%.2f TAA=%d debug=%d",
         o.quality,o.ao,o.shadow,o.reflection,o.highlight,o.haze,o.flakes,int(o.taa),o.debug);
    return o;
}
struct Submission {
    WGPUTextureView views[3];
    aurora::gfx::Range scene, snow;
    bool reverse;
};
static_assert(sizeof(Submission) <= aurora::gfx::InlineDrawPayloadSize);

struct Program {
    wgpu::BindGroupLayout bindings;
    wgpu::RenderPipeline pipeline;
    void create(const aurora::gfx::DrawContext& ctx, bool snow, bool reverse) {
        const auto& layout = ctx.layout;
        const char* label = snow ? "Rebuild ice" : "Rebuild scene";
        wgpu::ShaderSourceWGSL code{};
        code.code = snow ? kEnhancedSnow : kEnhancedScene;
        const wgpu::ShaderModuleDescriptor source{.nextInChain=&code, .label=label};
        auto module = ctx.device.CreateShaderModule(&source);
        std::array<wgpu::BindGroupLayoutEntry,4> entries{};
        const u32 inputs = snow ? 0u : 3u;
        for (u32 i=0; i<inputs; ++i) {
            entries[i] = {.binding=i, .visibility=wgpu::ShaderStage::Fragment,
                          .texture={.sampleType=wgpu::TextureSampleType::UnfilterableFloat,
                                    .viewDimension=wgpu::TextureViewDimension::e2D}};
        }
        entries[inputs] = {.binding=inputs,
            .visibility=snow ? wgpu::ShaderStage::Vertex : wgpu::ShaderStage::Fragment,
            .buffer={.type=wgpu::BufferBindingType::Uniform, .minBindingSize=snow ? 128u : 144u}};
        const wgpu::BindGroupLayoutDescriptor bgl{.label=label, .entryCount=inputs+1, .entries=entries.data()};
        bindings = ctx.device.CreateBindGroupLayout(&bgl);
        const wgpu::PipelineLayoutDescriptor pld{.label=label, .bindGroupLayoutCount=1, .bindGroupLayouts=&bindings};
        const auto pl = ctx.device.CreatePipelineLayout(&pld);
        const wgpu::BlendState blend{
            .color={.operation=wgpu::BlendOperation::Add, .srcFactor=wgpu::BlendFactor::SrcAlpha,
                    .dstFactor=wgpu::BlendFactor::OneMinusSrcAlpha},
            .alpha={.operation=wgpu::BlendOperation::Add, .srcFactor=wgpu::BlendFactor::Zero,
                    .dstFactor=wgpu::BlendFactor::One}};
        std::array<wgpu::ColorTargetState,aurora::gfx::MaxColorAttachments> targets{};
        for (u32 i=0; i<layout.colorAttachmentCount; ++i) {
            const bool output = i == aurora::gfx::SceneColorAttachmentIndex;
            targets[i] = {.format=layout.colorAttachments[i].format, .blend=output && snow ? &blend : nullptr,
                          .writeMask=output ? wgpu::ColorWriteMask::All : wgpu::ColorWriteMask::None};
        }
        const wgpu::FragmentState fragment{.module=module, .entryPoint="fs_main",
                                          .targetCount=layout.colorAttachmentCount, .targets=targets.data()};
        auto cmp = reverse ? wgpu::CompareFunction::GreaterEqual : wgpu::CompareFunction::LessEqual;
        const wgpu::DepthStencilState depth{.format=layout.depthStencilFormat, .depthWriteEnabled=false,
                                            .depthCompare=snow ? cmp : wgpu::CompareFunction::Always};
        const wgpu::RenderPipelineDescriptor spec{
            .label=label, .layout=pl, .vertex={.module=module,.entryPoint="vs_main"},
            .primitive={.topology=wgpu::PrimitiveTopology::TriangleList},
            .depthStencil=layout.depthStencilFormat != wgpu::TextureFormat::Undefined ? &depth : nullptr,
            .multisample={.count=layout.sampleCount}, .fragment=&fragment};
        pipeline = ctx.device.CreateRenderPipeline(&spec);
    }
};
void replay(const aurora::gfx::DrawContext& ctx, const wgpu::RenderPassEncoder& pass,
            const void* bytes, size_t size, void*) {
    if (size != sizeof(Submission)) return;
    Submission s;
    std::memcpy(&s,bytes,sizeof s);
    std::array<wgpu::BindGroupEntry,4> input{};
    for (u32 i=0; i<3; ++i) {
        input[i].binding = i;
        input[i].textureView = wgpu::TextureView::Acquire(s.views[i]);
    }
    if (!ctx.layout.colorAttachmentCount || !ctx.uniformBuffer) return;
    const auto& target=ctx.layout.colorAttachments[aurora::gfx::SceneColorAttachmentIndex];
    static std::unordered_map<u64, std::array<Program,3>> programs;
    auto& set = programs[ctx.layout.key];
    auto draw = [&](bool snow, aurora::gfx::Range range) {
        const auto slot = snow ? (s.reverse ? 2 : 1) : 0;
        auto& prog = set[slot];
        if (!prog.pipeline) prog.create(ctx,snow,s.reverse);
        const u32 n = snow ? 0u : 3u;
        input[n] = {.binding=n,.buffer=ctx.uniformBuffer,.offset=range.offset,.size=snow ? 128u : 144u};
        const wgpu::BindGroupDescriptor bgd{.label="Rebuild GFX", .layout=prog.bindings,
                                            .entryCount=n+1,.entries=input.data()};
        auto bg = ctx.device.CreateBindGroup(&bgd);
        pass.SetPipeline(prog.pipeline);
        pass.SetBindGroup(0,bg);
        pass.SetViewport(0.f,0.f,float(target.width),float(target.height),0.f,1.f);
        pass.SetScissorRect(0,0,target.width,target.height);
        pass.Draw(snow ? 6 : 3,snow ? 2048 : 1);
    };
    draw(false,s.scene);
    if (s.snow.size && ctx.layout.depthStencilFormat != wgpu::TextureFormat::Undefined)
        draw(true,s.snow);
}

struct Pass {
    u32 world = 0, gaps = 0, lastGapWorld = 0;
    bool flat = false, used = false, overlay = false;
};
struct Tracker {
    Pass current{};
    std::array<Pass,4> history{};
    size_t index = 0;
    u32 eligible = 0, queued = 0;
    u64 sky = ~0ull;
    float seconds = 0;
    u64 lastNs = 0;
    bool active = false;
};
Tracker state;
bool bypass = false;
bool geometrySelected() {
    static const bool selected = [] {
        const auto* key=std::getenv("MGS_GEOMETRY");
        return key && std::strcmp(key,"1")==0;
    }();
    return selected;
}
bool geometryWanted = true;
bool geometryChanged = false;
Options& options() {
    static Options opts = loadOptions();
    return opts;
}
bool snowReady(float* u, const float* scene, u32 width, u32 height) {
    if (options().split || options().flakes == 0.f || options().debug || !gameInPlay() || state.sky == ~0ull ||
        s_frames - state.sky > 8 || !regionId() || std::strcmp(regionId(),"GGSPA4")) return false;
    const auto addr = gameSym("StageSlotA");
    if (!addr) return false;
    const u8* stage = physPtr((addr + 0x30) & 0x01FFFFFFu,8);
    if (!stage || std::memcmp(stage,"area02a",7) || (stage[7] && stage[7] != '_')) return false;
    // PAL 1.2.0 has no CameraRecord symbol. Reject mismatched records and
    // invalid basis vectors instead of guessing another region's address.
    const u8* record = physPtr(0x80596CFCu & 0x01FFFFFFu,0x3A0);
    if (!record || be32(record+0x398) != 512 || be32(record+0x39c) != 448) return false;
    for (int i=0;i<16;++i) {
        u[i] = asFloat(be32(record + 0x40 + i * 4));
        if (!std::isfinite(u[i]) || std::abs(u[i]) > 1.e7f) return false;
    }
    for (int i=0;i<3;++i) {
        const auto* a = u + i*4;
        const auto* b = u + ((i+1)%3)*4;
        if (std::abs(a[0]*a[0]+a[1]*a[1]+a[2]*a[2]-1.f) > .05f ||
            std::abs(a[0]*b[0]+a[1]*b[1]+a[2]*b[2]) > .05f) return false;
        u[16+i] = -(a[0]*u[12]+a[1]*u[13]+a[2]*u[14]);
    }
    u[3] = u[7] = u[11] = 0.f; u[15] = 1.f;
    u[19] = state.seconds;
    std::copy_n(scene,4,u+20);
    u[24] = scene[20]; u[25] = scene[21];
    u[26] = scene[8]; u[27] = options().flakes;
    u[28] = scene[4]/float(width); u[29] = scene[5]/float(height);
    u[30] = scene[6]/float(width); u[31] = scene[7]/float(height);
    return true;
}
void submit() {
    auto& p = state.current;
    static bool noDepth = false;
    if (p.used || p.overlay || p.world < 20 || noDepth || !state.active || !s_inFrame || codecOpen()) return;
    const auto& opt = options();
    // is_offscreen reads recording state shared with the FIFO worker.
    fifo::drain();
    if (aurora::gfx::is_offscreen()) return;
    static auto type = aurora::gfx::register_draw_type({.label="Rebuild GFX", .draw=replay});
    const bool normals = opt.normals && aurora::gfx::sample_count()==1;
    aurora::gfx::ResolvedTargets snapshot;
    if (!aurora::gfx::resolve_pass({.color=true,.depth=true,.normal=normals},snapshot)) return;
    float f[14]{};
    const bool got = fifo::consume_enhanced_scene(f);
    if (!snapshot.depth) {
        noDepth = true;
        logf("gfx","Rebuild GFX skipped: no depth snapshot");
        return;
    }
    if (!snapshot.color || !snapshot.width || !snapshot.height || !got ||
        !aurora::gfx::frame_has_room(0,0,64*1024,0)) return;
    for (const float v : f) if (!std::isfinite(v)) return;
    if (std::abs(f[0])<.001f || std::abs(f[1])<.001f || std::abs(f[3])<.001f ||
        f[6]<1.f || f[7]<1.f || f[6]>float(snapshot.width)*2.f || f[7]>float(snapshot.height)*2.f) return;
    const bool validNormal = normals && bool(snapshot.normal);
    const bool reverse = aurora::gfx::uses_reversed_z();
    const float scene[36] = {
        f[0],f[1],f[2],f[3], f[4],f[5],f[6],f[7],
        float(reverse),float(validNormal),float(opt.quality),state.seconds,
        opt.ao,opt.shadow,opt.reflection,opt.highlight, opt.haze,float(opt.debug),f[10],f[11],
        f[8],f[9],f[12],f[13]*opt.light,
        opt.bloom,opt.sharp,((opt.taa && !opt.split) || aurora::gfx::sample_count()>1) ? 0.f : opt.aa,0.f,
        opt.diffuse,opt.ambient,opt.rim,opt.bounce, opt.contrast,opt.saturation,opt.wet,float(opt.split)
    };
    Submission data{};
    data.reverse = reverse;
    data.views[0] = snapshot.color.Get();
    data.views[1] = snapshot.depth.Get();
    data.views[2] = validNormal ? snapshot.normal.Get() : snapshot.color.Get();
    data.scene = aurora::gfx::push_uniform(reinterpret_cast<const u8*>(scene),sizeof scene);
    if (data.scene.size < sizeof scene) return;
    float snow[32]{};
    if (snowReady(snow,scene,snapshot.width,snapshot.height))
        data.snow = aurora::gfx::push_uniform(reinterpret_cast<const u8*>(snow),sizeof snow);
    for (auto v : data.views) wgpuTextureViewAddRef(v);
    if (!aurora::gfx::push_custom_draw(type,&data,sizeof data)) {
        for (auto v : data.views) wgpuTextureViewRelease(v);
        return;
    }
    p.used = true;
    static bool seen[4]{};
    const bool features[] = {true,validNormal,f[13]>0.f,data.snow.size>0};
    const char* names[] = {"scene","mesh normals","GX light","helipad snow"};
    for (int i=0; i<4; ++i) if (!seen[i] && features[i]) {
        seen[i] = true;
        logf("gfx","Rebuild GFX active: %s (%ux%u, pass %u)", names[i], snapshot.width,snapshot.height,unsigned(state.index));
    }
}
} // namespace enhanced

void graphicsKey(SDL_Keycode key) {
    if (key == SDLK_F2 && enhanced::geometrySelected()) {
        enhanced::geometryWanted = !enhanced::geometryWanted;
        enhanced::geometryChanged = true;
        return;
    }
    auto& o = enhanced::options();
    if (!o.quality) return;
    if (key == SDLK_F2) {
        o.split = !o.split;
        enhanced::bypass = false;
        logf("gfx","Rebuild Luces 03.1 split=%d",int(o.split));
    }
    if (key == SDLK_F3) {
        enhanced::bypass = !enhanced::bypass;
        logf("gfx","Rebuild GFX: %s",enhanced::bypass ? "bypass" : "enabled");
    }
    if (key == SDLK_F4) {
        o = enhanced::loadOptions();
        enhanced::bypass = false;
    }
}

void graphicsBegin() {
    // Apply F2 between frames. Do not mix the two mesh topologies during a frame.
    if (enhanced::geometrySelected() && enhanced::geometryChanged) {
        fifo::set_rebuild_geometry(enhanced::geometryWanted);
        enhanced::geometryChanged = false;
        const char* label = enhanced::geometryWanted ? "SUBDIVISION 03 ACTIVADA" : "GEOMETRIA ORIGINAL";
        toast(label, 1.4);
        logf("gfx","Rebuild GEO 03: %s",label);
    }
    const auto& opt = enhanced::options();
    auto& st = enhanced::state;
    if (!opt.quality) return;
    st.active = !enhanced::bypass && !settings::get().dlss && gameRunOn() && !gameInTitle() && !codecOpen();
    enhancedTemporal(st.active && opt.taa && !opt.split);
    const u64 now = SDL_GetTicksNS();
    if (st.active && st.lastNs && now > st.lastNs)
        st.seconds += std::min(.10f,float(now-st.lastNs)*1.e-9f);
    st.lastNs = now;
    if (!st.active) { st.sky = ~0ull; st.history = {}; }
}

void graphicsDraw(const u8* p, u32 len) {
    auto& st = enhanced::state;
    if (!st.active || !projectionKnown() || !s_inFrame || len < 3 || st.index >= st.history.size()) return;
    auto& here = st.current;
    const bool flat = s_xfProj[6] != 0;
    if (flat && (p[0] & 0xf8)==0x80 && be16(p+1)==4 && (s_bp[0x41] & 8) &&
        (s_bp[0x40] & 31)==31 && (s_bp[0xE2] & 2047)==15 &&
        (s_bp[0xE3] & 2047)==66 && ((s_bp[0xE3]>>12) & 2047)==66)
        st.sky = s_frames;
    if (!flat) {
        if (s_viewportWords == 0x3f && std::abs(asFloat(s_xfVp[0])) >= 200.f &&
            std::abs(asFloat(s_xfVp[1])) >= 97.f) {
            ++here.world;
            here.flat = false;
        }
        return;
    }
    if (!here.world || here.flat) return;
    here.flat = true;
    ++here.gaps;
    here.lastGapWorld = here.world;
    // Learn the final 3D -> 2D boundary independently per display copy.
    // Avoid a late pass over menus if the sequence changes abruptly.
    const auto& last = st.history[st.index];
    if (last.world >= 20 && (here.world + std::max(3u,last.world/40u) >= last.world ||
        (here.gaps >= last.gaps && last.gaps && here.world*2 >= last.world)))
        enhanced::submit();
}
// An explicit overlay bracket precedes some HUD draws even on camera cuts.
void graphicsOverlay() {
    auto& st = enhanced::state;
    if (!st.active || st.index >= st.history.size() || !st.current.world) return;
    if (!st.current.flat) enhanced::submit();
    st.current.overlay = true;
}
void graphicsCopy() {
    auto& st = enhanced::state;
    if (!st.active || st.index >= st.history.size()) return;
    // Some views return to the world after a flat effect and copy directly.
    // Avoid a late pass if only a few perspective primitives followed the UI.
    const auto& p = st.current;
    if (!p.flat && (!p.gaps || p.world - p.lastGapWorld >= 20)) enhanced::submit();
    if (p.world >= 20) {
        ++st.eligible;
        if (p.used) ++st.queued;
        if (st.eligible == 1 || st.eligible == 120 || st.eligible % 1800 == 0)
            logf("gfx","Rebuild Luces 03.1 queued=%u eligible=%u",unsigned(st.queued),unsigned(st.eligible));
    }
    st.history[st.index++] = st.current;
    st.current = {};
}
void graphicsEnd() {
    auto& st = enhanced::state;
    for (size_t i=st.index;i<st.history.size();++i) st.history[i] = {};
    st.index = 0;
    st.current = {};
    st.active = false;
}
void graphicsReset() {
    enhanced::state = {};
    if (enhanced::options().quality) enhancedTemporal(false);
}
