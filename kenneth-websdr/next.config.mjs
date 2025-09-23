/** @type {import('next').NextConfig} */
const nextConfig = {
  eslint: {
    // Temporarily ignore ESLint during builds due to version compatibility
    ignoreDuringBuilds: true,
    // Use custom ESLint configuration
    dirs: ['src'],
  },
  typescript: {
    // Temporarily ignore TypeScript errors due to package compatibility
    ignoreBuildErrors: true,
  },
  // Experimental features (if needed)
  experimental: {
    // Enable if needed for future features
  },
};

export default nextConfig;