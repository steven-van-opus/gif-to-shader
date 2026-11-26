// Comet Dial. One Image pass, using only iResolution and iTime.
const float TAU = 6.28318530718;
const vec2 ORBIT = vec2(57.0, 40.0);

vec2 orbit(float angle) {
    return ORBIT * vec2(cos(angle), sin(angle));
}

float stroke(float distance, float width) {
    return 1.0 - smoothstep(width - 0.6, width + 0.6, abs(distance));
}

float glow(vec2 offset, float radius) {
    vec2 p = offset / radius;
    return exp(-dot(p, p));
}

void mainImage(out vec4 fragColor, in vec2 fragCoord) {
    // Use the reference coordinates, with Y increasing toward the bottom.
    vec2 p = (fragCoord - 0.5 * iResolution.xy) * 192.0 / iResolution.y;
    p.y = -p.y;

    float radius = length(p);
    float vignette = pow(max(0.0, 1.0 - radius / 96.0), 1.4);
    vec3 color = vec3(6.0, 12.0, 26.0) + vec3(9.0, 14.0, 19.0) * vignette;

    color += vec3(22.0, 30.0, 48.0) * glow(mod(p + 6.0, 12.0) - 6.0, 0.7);
    color += vec3(34.0, 47.0, 65.0) * stroke(radius - 75.0, 0.6);
    color += vec3(16.0, 36.0, 63.0) * stroke(radius - 69.0, 0.6);
    color += vec3(25.0, 71.0, 72.0) * stroke((length(p / ORBIT) - 1.0) * ORBIT.y, 0.55);

    float turn = atan(p.y, p.x) / TAU * 32.0;
    float tickIndex = floor(turn + 0.5);
    float tickStart = mix(78.0, 76.0, 1.0 - step(0.5, mod(tickIndex, 4.0)));
    float tickSpread = (turn - tickIndex) * max(radius, 1.0) * TAU / 32.0;
    float tick = smoothstep(tickStart - 0.6, tickStart + 0.6, radius)
               * (1.0 - smoothstep(80.4, 81.6, radius)) * stroke(tickSpread, 0.48);
    color += vec3(53.0, 78.0, 108.0) * tick;

    float crosshair = max(
        stroke(p.x, 0.5) * (1.0 - smoothstep(6.5, 7.5, abs(p.y))),
        stroke(p.y, 0.5) * (1.0 - smoothstep(6.5, 7.5, abs(p.x)))
    );
    color += vec3(43.0, 66.0, 84.0) * crosshair;

    float angle = TAU * (fract(iTime / 1.1) - 0.25);
    for (int index = 18; index >= 1; index--) {
        float strength = 1.0 - float(index) / 19.0;
        vec2 offset = p - orbit(angle - float(index) * 0.064);
        color += vec3(4.0, 37.0, 43.0) * strength * glow(offset, 1.7 + 2.3 * strength);
        color += vec3(48.0, 88.0, 70.0) * strength * glow(offset, 0.7 + 0.95 * strength);
    }

    vec2 head = p - orbit(angle);
    color += vec3(85.0, 39.0, 16.0) * glow(head, 10.8);
    color += vec3(65.0, 21.0, 9.0) * glow(head, 5.5);
    color = mix(color, vec3(255.0, 190.0, 105.0), 1.0 - smoothstep(3.2, 4.2, length(head)));
    color = mix(color, vec3(255.0, 248.0, 210.0), 1.0 - smoothstep(1.2, 2.2, length(head)));
    float flare = max(glow(head * vec2(1.0, 12.0), 3.9), glow(head * vec2(12.0, 1.0), 3.9));
    color += vec3(30.0, 25.0, 16.0) * flare;

    fragColor = vec4(clamp(color / 255.0, 0.0, 1.0), 1.0);
}
