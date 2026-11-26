"""Render a single Shadertoy Image pass to local PNGs."""

from base64 import b64decode

CREATE_RENDERER = r"""
({source, width, height}) => {
    const canvas = document.createElement("canvas");
    canvas.width = width;
    canvas.height = height;
    const gl = canvas.getContext("webgl2", {alpha: false, antialias: false, preserveDrawingBuffer: true});
    if (!gl) throw Error("Chromium could not start WebGL2.");

    function compile(kind, code) {
        const shader = gl.createShader(kind);
        gl.shaderSource(shader, code);
        gl.compileShader(shader);
        if (!gl.getShaderParameter(shader, gl.COMPILE_STATUS)) {
            throw Error(gl.getShaderInfoLog(shader));
        }
        return shader;
    }

    const vertex = compile(gl.VERTEX_SHADER, [
        "#version 300 es",
        "const vec2 corners[3] = vec2[3](vec2(-1,-1), vec2(3,-1), vec2(-1,3));",
        "void main() { gl_Position = vec4(corners[gl_VertexID], 0.0, 1.0); }",
    ].join("\n"));
    const fragment = compile(gl.FRAGMENT_SHADER, [
        "#version 300 es",
        "precision highp float;",
        "uniform vec3 iResolution;",
        "uniform float iTime;",
        "uniform int iFrame;",
        "out vec4 outputColor;",
        "#line 1",
        source,
        "void main() { mainImage(outputColor, gl_FragCoord.xy); }",
    ].join("\n"));

    const program = gl.createProgram();
    gl.attachShader(program, vertex);
    gl.attachShader(program, fragment);
    gl.linkProgram(program);
    if (!gl.getProgramParameter(program, gl.LINK_STATUS)) {
        throw Error(gl.getProgramInfoLog(program));
    }
    gl.useProgram(program);
    gl.bindVertexArray(gl.createVertexArray());
    gl.disable(gl.DITHER);
    gl.uniform3f(gl.getUniformLocation(program, "iResolution"), width, height, 1);
    const timeUniform = gl.getUniformLocation(program, "iTime");
    const frameUniform = gl.getUniformLocation(program, "iFrame");

    window.captureFrame = ({index, seconds}) => {
        gl.uniform1f(timeUniform, seconds);
        gl.uniform1i(frameUniform, index);
        gl.drawArrays(gl.TRIANGLES, 0, 3);
        const url = canvas.toDataURL("image/png");
        if (!url.startsWith("data:image/png;base64,")) throw Error("PNG capture failed.");
        return url.split(",", 2)[1];
    };
}
"""


def render_pngs(source, width, height, samples, chromium=None):
    try:
        from playwright.sync_api import Error as BrowserError, sync_playwright
    except ImportError as error:
        raise ValueError("Install Playwright to render, or compare your own exported frames.") from error

    try:
        with sync_playwright() as driver:
            with driver.chromium.launch(
                executable_path=chromium, args=["--enable-unsafe-swiftshader"]
            ) as browser:
                context = browser.new_context(offline=True)
                page = context.new_page()
                page.evaluate(CREATE_RENDERER, {"source": source, "width": width, "height": height})
                for index, seconds in enumerate(samples):
                    encoded = page.evaluate("sample => window.captureFrame(sample)", {
                        "index": index,
                        "seconds": seconds,
                    })
                    yield b64decode(encoded)
    except BrowserError as error:
        raise ValueError(f"Chromium could not render the shader. {error}") from error
