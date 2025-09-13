import type { NextConfig } from 'next'
import path from 'path'

const nextConfig: NextConfig = {
  // Silence workspace root inference warning by explicitly setting the project root
  outputFileTracingRoot: path.join(__dirname, '..'),
  experimental: {
    reactCompiler: false,
  },
  images: {
    remotePatterns: [
      {
        protocol: 'http',
        hostname: 'localhost',
        port: '8000',
        pathname: '/api/**',
      },
      {
        protocol: 'http', 
        hostname: 'localhost',
        port: '8073',
        pathname: '/**',
      }
    ],
  }
}

export default nextConfig
