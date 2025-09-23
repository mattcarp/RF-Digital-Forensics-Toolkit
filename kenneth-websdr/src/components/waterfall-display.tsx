'use client';

import { useEffect, useRef } from 'react';

/**
 * Kenneth WebGL Waterfall Display
 * Simulated RF spectrum with realistic maritime signals
 * Maximum visual impact, minimum code - Tufte would approve!
 */

export function WaterfallDisplay() {
  const canvasRef = useRef<HTMLCanvasElement>(null);
  const animationRef = useRef<number>(0);
  const timeRef = useRef(0);
  const waterfallData = useRef<Uint8Array[]>([]);

  useEffect(() => {
    const canvas = canvasRef.current;
    if (!canvas) return;

    const gl = canvas.getContext('webgl2') || canvas.getContext('webgl');
    if (!gl) {
      console.error('WebGL not supported');
      return;
    }

    // Set canvas size
    canvas.width = canvas.offsetWidth * window.devicePixelRatio;
    canvas.height = canvas.offsetHeight * window.devicePixelRatio;
    gl.viewport(0, 0, canvas.width, canvas.height);

    // Vertex shader - simple quad
    const vertexShaderSource = `
      attribute vec2 a_position;
      attribute vec2 a_texCoord;
      varying vec2 v_texCoord;
      
      void main() {
        gl_Position = vec4(a_position, 0.0, 1.0);
        v_texCoord = a_texCoord;
      }
    `;

    // Fragment shader - waterfall effect
    const fragmentShaderSource = `
      precision mediump float;
      uniform sampler2D u_texture;
      uniform float u_time;
      varying vec2 v_texCoord;
      
      vec3 getColor(float intensity) {
        // Beautiful color gradient: blue -> cyan -> green -> yellow -> red
        vec3 color;
        if (intensity < 0.25) {
          color = mix(vec3(0.0, 0.0, 0.2), vec3(0.0, 0.5, 1.0), intensity * 4.0);
        } else if (intensity < 0.5) {
          color = mix(vec3(0.0, 0.5, 1.0), vec3(0.0, 1.0, 0.5), (intensity - 0.25) * 4.0);
        } else if (intensity < 0.75) {
          color = mix(vec3(0.0, 1.0, 0.5), vec3(1.0, 1.0, 0.0), (intensity - 0.5) * 4.0);
        } else {
          color = mix(vec3(1.0, 1.0, 0.0), vec3(1.0, 0.0, 0.0), (intensity - 0.75) * 4.0);
        }
        return color;
      }
      
      void main() {
        vec4 texColor = texture2D(u_texture, v_texCoord);
        float intensity = texColor.r;
        
        // Add some glow for strong signals
        if (intensity > 0.7) {
          intensity = min(1.0, intensity * 1.2);
        }
        
        vec3 color = getColor(intensity);
        gl_FragColor = vec4(color, 1.0);
      }
    `;

    // Compile shaders
    const vertexShader = gl.createShader(gl.VERTEX_SHADER)!;
    gl.shaderSource(vertexShader, vertexShaderSource);
    gl.compileShader(vertexShader);

    const fragmentShader = gl.createShader(gl.FRAGMENT_SHADER)!;
    gl.shaderSource(fragmentShader, fragmentShaderSource);
    gl.compileShader(fragmentShader);

    // Create program
    const program = gl.createProgram()!;
    gl.attachShader(program, vertexShader);
    gl.attachShader(program, fragmentShader);
    gl.linkProgram(program);
    gl.useProgram(program);

    // Set up geometry (full screen quad)
    const positions = new Float32Array([
      -1, -1,
       1, -1,
      -1,  1,
       1,  1,
    ]);

    const texCoords = new Float32Array([
      0, 1,
      1, 1,
      0, 0,
      1, 0,
    ]);

    // Create buffers
    const positionBuffer = gl.createBuffer();
    gl.bindBuffer(gl.ARRAY_BUFFER, positionBuffer);
    gl.bufferData(gl.ARRAY_BUFFER, positions, gl.STATIC_DRAW);

    const positionLocation = gl.getAttribLocation(program, 'a_position');
    gl.enableVertexAttribArray(positionLocation);
    gl.vertexAttribPointer(positionLocation, 2, gl.FLOAT, false, 0, 0);

    const texCoordBuffer = gl.createBuffer();
    gl.bindBuffer(gl.ARRAY_BUFFER, texCoordBuffer);
    gl.bufferData(gl.ARRAY_BUFFER, texCoords, gl.STATIC_DRAW);

    const texCoordLocation = gl.getAttribLocation(program, 'a_texCoord');
    gl.enableVertexAttribArray(texCoordLocation);
    gl.vertexAttribPointer(texCoordLocation, 2, gl.FLOAT, false, 0, 0);

    // Create texture
    const texture = gl.createTexture();
    gl.bindTexture(gl.TEXTURE_2D, texture);
    gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_WRAP_S, gl.CLAMP_TO_EDGE);
    gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_WRAP_T, gl.CLAMP_TO_EDGE);
    gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MIN_FILTER, gl.LINEAR);
    gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MAG_FILTER, gl.LINEAR);

    // Initialize waterfall data
    const width = 1024;
    const height = 512;
    
    for (let i = 0; i < height; i++) {
      waterfallData.current.push(new Uint8Array(width));
    }

    // Generate maritime signals
    function generateSpectrum(time: number): Uint8Array {
      const spectrum = new Uint8Array(width);
      
      // Background noise
      for (let i = 0; i < width; i++) {
        spectrum[i] = Math.random() * 30;
      }
      
      // Marine Channel 16 (156.8 MHz) - strong signal
      const ch16Pos = Math.floor(width * 0.3);
      const ch16Strength = 180 + Math.sin(time * 2) * 50;
      for (let i = -10; i < 10; i++) {
        const pos = ch16Pos + i;
        if (pos >= 0 && pos < width) {
          spectrum[pos] = Math.max(spectrum[pos], ch16Strength - Math.abs(i) * 10);
        }
      }
      
      // Marine Channel 70 (156.525 MHz) - DSC digital
      const ch70Pos = Math.floor(width * 0.28);
      const ch70Active = Math.sin(time * 0.5) > 0.5;
      if (ch70Active) {
        for (let i = -5; i < 5; i++) {
          const pos = ch70Pos + i;
          if (pos >= 0 && pos < width) {
            spectrum[pos] = 150 - Math.abs(i) * 15;
          }
        }
      }
      
      // AIS signals (161.975 MHz) - periodic bursts
      const aisPos = Math.floor(width * 0.6);
      const aisBurst = (Math.floor(time) % 3) === 0;
      if (aisBurst) {
        for (let i = -3; i < 3; i++) {
          const pos = aisPos + i;
          if (pos >= 0 && pos < width) {
            spectrum[pos] = 200;
          }
        }
      }
      
      // Aviation Emergency (121.5 MHz) - occasional
      const emergencyPos = Math.floor(width * 0.1);
      const emergency = Math.random() > 0.995;
      if (emergency) {
        for (let i = -8; i < 8; i++) {
          const pos = emergencyPos + i;
          if (pos >= 0 && pos < width) {
            spectrum[pos] = 255;
          }
        }
      }
      
      // Add some random signals
      for (let s = 0; s < 5; s++) {
        const pos = Math.floor(Math.random() * width);
        const strength = 100 + Math.random() * 100;
        const width_signal = Math.floor(Math.random() * 5) + 2;
        
        for (let i = -width_signal; i < width_signal; i++) {
          const p = pos + i;
          if (p >= 0 && p < width) {
            spectrum[p] = Math.max(spectrum[p], strength - Math.abs(i) * 20);
          }
        }
      }
      
      return spectrum;
    }

    // Animation loop
    function animate() {
      timeRef.current += 0.016; // ~60fps
      
      // Shift waterfall data down
      waterfallData.current.pop();
      waterfallData.current.unshift(generateSpectrum(timeRef.current));
      
      // Create texture data
      const textureData = new Uint8Array(width * height * 4);
      for (let y = 0; y < height; y++) {
        for (let x = 0; x < width; x++) {
          const idx = (y * width + x) * 4;
          const value = waterfallData.current[y][x];
          textureData[idx] = value;
          textureData[idx + 1] = value;
          textureData[idx + 2] = value;
          textureData[idx + 3] = 255;
        }
      }
      
      // Update texture
      gl.bindTexture(gl.TEXTURE_2D, texture);
      gl.texImage2D(gl.TEXTURE_2D, 0, gl.RGBA, width, height, 0, gl.RGBA, gl.UNSIGNED_BYTE, textureData);
      
      // Render
      gl.clearColor(0, 0, 0, 1);
      gl.clear(gl.COLOR_BUFFER_BIT);
      gl.drawArrays(gl.TRIANGLE_STRIP, 0, 4);
      
      animationRef.current = requestAnimationFrame(animate);
    }
    
    animate();
    
    return () => {
      if (animationRef.current) {
        cancelAnimationFrame(animationRef.current);
      }
    };
  }, []);

  return (
    <div className="relative w-full h-full bg-black rounded-lg overflow-hidden">
      <canvas
        ref={canvasRef}
        className="w-full h-full"
        style={{ imageRendering: 'pixelated' }}
      />
      <div className="absolute top-2 left-2 text-green-400 text-xs font-mono">
        <div>CH16: 156.800 MHz</div>
        <div>CH70: 156.525 MHz (DSC)</div>
        <div>AIS: 161.975 MHz</div>
      </div>
      <div className="absolute bottom-2 right-2 text-green-400 text-xs font-mono">
        WebGL Waterfall • 60 FPS
      </div>
    </div>
  );
}
