import { defineConfig, mergeConfig } from 'vite'
import base from './vite.config'

// Static, read-only demo served by GitHub Pages from /dbt-Workbench/app/.
export default mergeConfig(
  base,
  defineConfig({
    define: { 'import.meta.env.VITE_DEMO_MODE': JSON.stringify('true') },
    base: '/dbt-Workbench/app/',
    build: { outDir: 'dist-demo' },
  }),
)
