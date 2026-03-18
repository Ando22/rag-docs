import { loadEnvConfig } from "@next/env";
import type { NextConfig } from "next";
import path from "node:path";

loadEnvConfig(process.cwd());
loadEnvConfig(path.join(process.cwd(), ".."));

const nextConfig: NextConfig = {
  reactStrictMode: true,
};

export default nextConfig;
