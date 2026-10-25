#version 330

in vec2 fragCoord;
out vec4 fragColor;

uniform float bars[512];
uniform int bars_count;
uniform int bar_spacing;
uniform vec3 u_resolution;
uniform vec4 bar_bottom_color;
uniform vec4 bar_top_color;

void main() {
    fragColor = vec4(0.0);
    if (bars_count <= 0) return;

    int bar = clamp(int(float(bars_count) * fragCoord.x), 0, bars_count - 1);
    float width = u_resolution.x / float(bars_count);
    float x = fragCoord.x * u_resolution.x - float(bar) * width;
    float gap = max(float(bar_spacing), 2.0);
    float height = clamp(bars[bar], 0.0, 1.0);
    if (x >= width - gap || fragCoord.y > height) return;

    vec4 color = mix(bar_bottom_color, bar_top_color, clamp(fragCoord.y, 0.0, 1.0));
    // GTK composites the GLArea using premultiplied alpha.
    fragColor = vec4(color.rgb * color.a, color.a);
}
