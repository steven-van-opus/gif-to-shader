// Replace the loop length and orbit with measurements from your GIF.
// Paste into the Image tab in Shadertoy, or use gif_shader.py render.
const float LOOP_SECONDS = 1.0;
const float TAU = 6.28318530718;

void mainImage(out vec4 fragColor, in vec2 fragCoord) {
    vec2 point = (fragCoord - 0.5 * iResolution.xy) / iResolution.y;
    float phase = fract(iTime / LOOP_SECONDS);
    vec2 spark = vec2(0.24, 0.15) * vec2(cos(TAU * phase), sin(TAU * phase));
    float distanceToSpark = length(point - spark);
    float glow = exp(-distanceToSpark * 50.0);
    float core = 1.0 - smoothstep(0.008, 0.014, distanceToSpark);
    vec3 color = vec3(0.025, 0.045, 0.085) + (0.45 * glow + core) * vec3(0.7, 0.55, 0.28);
    fragColor = vec4(clamp(color, 0.0, 1.0), 1.0);
}
