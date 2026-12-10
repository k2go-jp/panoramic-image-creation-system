import type { NextConfig } from "next";

// 静的なページとして書き出す (out/)。runs.json とタイルは同じサーバーの
// NEXT_PUBLIC_SITE_URL (既定 /site) から読む。
const nextConfig: NextConfig = {
  output: "export",
};

export default nextConfig;
