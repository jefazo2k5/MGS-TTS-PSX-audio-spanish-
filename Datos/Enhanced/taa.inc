// Native TAA for the TemporalUpscaler interface installed by Aurora patch 0069.
// Include in rt::gfx's anonymous namespace, with kEnhancedTaa already defined.
// No external vendor runtime. Recording owns adapter state, the render worker
// owns lastEvaluated. In-flight frames keep old sizes alive independently.
namespace enhanced_taa {

struct Surfaces {
    wgpu::Device device;
    wgpu::Queue queue;
    wgpu::TextureFormat format = wgpu::TextureFormat::Undefined;
    uint32_t width = 0, height = 0;
    wgpu::Texture color, depth, motion, history[2];
    wgpu::TextureView target[2];
    wgpu::Buffer phase;
    wgpu::RenderPipeline pipeline;
    wgpu::BindGroup bind[2];
    uint64_t lastEvaluated = 0; // accessed only on the render worker

    bool create(uint32_t w, uint32_t h, wgpu::TextureFormat cf) {
        device = aurora::gfx::device();
        queue = aurora::gfx::queue();
        if (!device || !queue || cf == wgpu::TextureFormat::Undefined) return false;
        width = w;
        height = h;
        format = cf;
        auto make = [&](const char* name, wgpu::TextureFormat f, wgpu::TextureUsage usage) {
            const wgpu::TextureDescriptor desc{.label = name,
                                                .usage = usage | wgpu::TextureUsage::TextureBinding,
                                                .size = {w, h, 1},
                                                .format = f};
            return device.CreateTexture(&desc);
        };
        color = make("Enhanced TAA scene", cf, wgpu::TextureUsage::CopyDst);
        depth = make("Enhanced TAA depth", wgpu::TextureFormat::R32Float, wgpu::TextureUsage::RenderAttachment);
        motion = make("Enhanced TAA motion", wgpu::TextureFormat::RG16Float, wgpu::TextureUsage::CopyDst);
        if (!color || !depth || !motion) return false;
        for (uint32_t i = 0; i < 2; ++i) {
            history[i] = make("Enhanced TAA history", wgpu::TextureFormat::RGBA16Float,
                              wgpu::TextureUsage::RenderAttachment);
            if (!history[i]) return false;
            target[i] = history[i].CreateView();
        }

        const wgpu::BufferDescriptor pd{.label = "Enhanced TAA phase",
                                         .usage = wgpu::BufferUsage::Uniform | wgpu::BufferUsage::CopyDst,
                                         .size = 16};
        phase = device.CreateBuffer(&pd);
        if (!phase) return false;
        wgpu::ShaderSourceWGSL source{};
        source.code = kEnhancedTaa;
        const wgpu::ShaderModuleDescriptor md{.nextInChain = &source, .label = "Enhanced TAA"};
        const auto shader = device.CreateShaderModule(&md);
        if (!shader) return false;
        wgpu::BindGroupLayoutEntry slots[5]{};
        for (uint32_t i = 0; i < 4; ++i) {
            slots[i] = {.binding = i,
                        .visibility = wgpu::ShaderStage::Fragment,
                        .texture = {.sampleType = wgpu::TextureSampleType::UnfilterableFloat,
                                    .viewDimension = wgpu::TextureViewDimension::e2D}};
        }
        slots[4] = {.binding = 4,
                    .visibility = wgpu::ShaderStage::Fragment,
                    .buffer = {.type = wgpu::BufferBindingType::Uniform, .minBindingSize = 16}};
        const wgpu::BindGroupLayoutDescriptor bl{.label = "Enhanced TAA", .entryCount = 5, .entries = slots};
        const auto bgl = device.CreateBindGroupLayout(&bl);
        const wgpu::PipelineLayoutDescriptor pl{.label = "Enhanced TAA", .bindGroupLayoutCount = 1,
                                                 .bindGroupLayouts = &bgl};
        const auto layout = device.CreatePipelineLayout(&pl);
        const wgpu::ColorTargetState attachment{.format = wgpu::TextureFormat::RGBA16Float};
        const wgpu::FragmentState fs{.module = shader, .entryPoint = "fs_main", .targetCount = 1,
                                     .targets = &attachment};
        const wgpu::RenderPipelineDescriptor rp{.label = "Enhanced TAA",
                                                 .layout = layout,
                                                 .vertex = {.module = shader, .entryPoint = "vs_main"},
                                                 .primitive = {.topology = wgpu::PrimitiveTopology::TriangleList},
                                                 .fragment = &fs};
        pipeline = device.CreateRenderPipeline(&rp);
        if (!pipeline) return false;
        for (uint32_t i = 0; i < 2; ++i) {
            const wgpu::BindGroupEntry resources[] = {
                {.binding = 0, .textureView = color.CreateView()},
                {.binding = 1, .textureView = depth.CreateView()},
                {.binding = 2, .textureView = motion.CreateView()},
                {.binding = 3, .textureView = target[i ^ 1u]},
                {.binding = 4, .buffer = phase, .size = 16},
            };
            const wgpu::BindGroupDescriptor bg{.label = "Enhanced TAA", .layout = bgl,
                                                .entryCount = 5, .entries = resources};
            bind[i] = device.CreateBindGroup(&bg);
            if (!bind[i]) return false;
        }
        return true;
    }
};

struct Frame final : aurora::gfx::TemporalFrame {
    std::shared_ptr<Surfaces> set;
    uint64_t id;
    uint32_t slot;
    Frame(const std::shared_ptr<Surfaces>& surfaces, uint64_t serial)
        : set(surfaces), id(serial), slot(uint32_t(serial & 1u)) {
        color = set->color;
        depth = set->depth;
        motion = set->motion;
        output = set->history[slot];
    }
    void open() override {}
    void evaluate(const aurora::gfx::TemporalFrameInfo& info) override {
        // Queue ordering: Aurora inputs -> temporal pass -> Aurora placement.
        // Aurora reads RGB only and retains the scene's original alpha.
        const bool reset = info.reset || !set->lastEvaluated || set->lastEvaluated + 1 != id;
        const float phaseData[4] = {info.jitterX, info.jitterY, reset ? 1.f : 0.f, 0.f};
        set->queue.WriteBuffer(set->phase, 0, phaseData, sizeof phaseData);
        const wgpu::CommandEncoderDescriptor desc{.label = "Enhanced TAA resolve"};
        const auto encoder = set->device.CreateCommandEncoder(&desc);
        const wgpu::RenderPassColorAttachment attachment{
            .view = set->target[slot], .loadOp = wgpu::LoadOp::Clear, .storeOp = wgpu::StoreOp::Store};
        const wgpu::RenderPassDescriptor pd{.label = "Enhanced TAA resolve", .colorAttachmentCount = 1,
                                             .colorAttachments = &attachment};
        const auto pass = encoder.BeginRenderPass(&pd);
        pass.SetPipeline(set->pipeline);
        pass.SetBindGroup(0, set->bind[slot]);
        pass.Draw(3);
        pass.End();
        const auto commands = encoder.Finish();
        set->queue.Submit(1, &commands);
        set->lastEvaluated = id;
    }
    void close() override {}
};

struct Adapter final : aurora::gfx::TemporalUpscaler {
    std::shared_ptr<Surfaces> set;
    uint64_t serial = 0;
    bool broken = false;
    bool render_size(uint32_t w, uint32_t h, uint32_t& rw, uint32_t& rh) override {
        if (broken || w < 128 || h < 128) return false;
        rw = w;
        rh = h;
        return true;
    }
    std::shared_ptr<aurora::gfx::TemporalFrame> begin(const aurora::gfx::TemporalFrameInfo& info) override {
        if (broken || !info.renderWidth || !info.renderHeight || info.renderWidth != info.outputWidth ||
            info.renderHeight != info.outputHeight) return nullptr;
        const auto cf = aurora::gfx::color_format();
        if (!set || set->width != info.renderWidth || set->height != info.renderHeight || set->format != cf ||
            set->device.Get() != aurora::gfx::device().Get()) {
            auto next = std::make_shared<Surfaces>();
            if (!next->create(info.renderWidth, info.renderHeight, cf)) {
                logf("gfx", "Enhanced TAA unavailable: creating WebGPU resources failed");
                broken = true;
                return nullptr;
            }
            set = next;
            serial = 0;
            logf("gfx", "Enhanced TAA native %ux%u", info.renderWidth, info.renderHeight);
        }
        return std::make_shared<Frame>(set, ++serial);
    }
};
} // namespace enhanced_taa

// Recording thread, before dlss::update(). Wait for that function to release
// an existing DLSS adapter before claiming the slot on the following frame.
void enhancedTemporal(bool enable) {
    static enhanced_taa::Adapter adapter;
    static bool installed = false, dlssLast = false;
    const bool reserved = settings::get().dlss != 0;
    const bool wanted = enable && !reserved && !dlssLast && !adapter.broken &&
                        aurora::gfx::sample_count() == 1 && aurora::gfx::uses_reversed_z();
    dlssLast = reserved;
    if (installed == wanted) return;
    if (wanted) {
        aurora::gfx::set_temporal_upscaler(&adapter);
    } else {
        aurora::gfx::set_temporal_upscaler(nullptr);
        adapter.set.reset();
        adapter.serial = 0;
    }
    installed = wanted;
}
