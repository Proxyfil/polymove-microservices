<script>
	import '../app.css';
	import { page } from '$app/stores';
</script>

<nav style="background: white; border-bottom: 1px solid #e5e7eb; padding: 1rem 0; margin-bottom: 2rem;">
	<div class="container" style="display: flex; justify-content: space-between; align-items: center;">
		<div style="display: flex; gap: 2rem; align-items: center;">
			<h2 style="margin: 0;">🎓 PolyMove</h2>
			<div style="display: flex; gap: 1rem;">
				<a href="/" class:active={$page.url.pathname === '/'} style="text-decoration: none; color: {$page.url.pathname === '/' ? 'var(--primary-color)' : 'var(--text-secondary)'}; font-weight: 500;">
					Offers Explorer
				</a>
				<a href="/dashboard" class:active={$page.url.pathname === '/dashboard'} style="text-decoration: none; color: {$page.url.pathname === '/dashboard' ? 'var(--primary-color)' : 'var(--text-secondary)'}; font-weight: 500;">
					My Dashboard
				</a>
				<a href="/dashboard/settings" class:active={$page.url.pathname === '/dashboard/settings'} style="text-decoration: none; color: {$page.url.pathname === '/dashboard/settings' ? 'var(--primary-color)' : 'var(--text-secondary)'}; font-weight: 500;">
					Preferences
				</a>
			</div>
		</div>
	</div>
</nav>

<main class="container" style="padding-bottom: 3rem;">
	<slot />
</main>

<style>
	a.active {
		color: var(--primary-color) !important;
		font-weight: 600;
	}
</style>
