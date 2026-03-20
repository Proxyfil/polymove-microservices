import { sveltekit } from '@sveltejs/kit/vite';
import { defineConfig } from 'vite';

export default defineConfig({
	plugins: [sveltekit()],
	server: {
		proxy: {
			'/api': {
				target: 'http://localhost:8080',
				changeOrigin: true,
				rewrite: (path) => path.replace(/^\/api/, '')
			},
			'/laposte-api': {
				target: 'http://localhost:8082',
				changeOrigin: true,
				rewrite: (path) => path.replace(/^\/laposte-api/, '')
			}
		}
	}
});
