<script>
	export let news;

	function formatDate(dateString) {
		if (!dateString) return '';
		return new Date(dateString).toLocaleDateString('en-US', { 
			month: 'short', 
			day: 'numeric',
			year: 'numeric'
		});
	}

	function getTagColor(tag) {
		const colors = {
			innovation: '#3b82f6',
			crime: '#ef4444',
			economy: '#10b981',
			culture: '#8b5cf6',
			technology: '#0ea5e9',
			startups: '#f59e0b'
		};
		return colors[tag.toLowerCase()] || '#6b7280';
	}
</script>

<div class="news-list">
	{#each news.slice(0, 3) as item}
		<div class="news-item">
			<h5 style="font-size: 0.875rem; margin-bottom: 0.25rem; font-weight: 600;">
				{item.name}
			</h5>
			<p class="text-secondary" style="font-size: 0.75rem; margin-bottom: 0.5rem;">
				{item.source} • {formatDate(item.date)}
			</p>
			{#if item.tags && item.tags.length > 0}
				<div style="display: flex; gap: 0.25rem; flex-wrap: wrap;">
					{#each item.tags as tag}
						<span 
							class="tag" 
							style="background-color: {getTagColor(tag)}; color: white; padding: 0.125rem 0.5rem; border-radius: 9999px; font-size: 0.625rem; font-weight: 500;"
						>
							{tag}
						</span>
					{/each}
				</div>
			{/if}
		</div>
	{/each}
</div>

<style>
	.news-list {
		display: flex;
		flex-direction: column;
		gap: 0.75rem;
	}

	.news-item {
		padding: 0.75rem;
		background: var(--bg-color);
		border-radius: 6px;
		border-left: 3px solid var(--primary-color);
	}
</style>
