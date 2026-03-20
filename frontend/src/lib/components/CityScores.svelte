<script>
	export let scores;

	const scoreCategories = [
		{ key: 'safety', label: 'Safety', emoji: '🔒', color: '#10b981' },
		{ key: 'economy', label: 'Economy', emoji: '💰', color: '#3b82f6' },
		{ key: 'quality_of_life', label: 'Quality of Life', emoji: '🌟', color: '#f59e0b' },
		{ key: 'culture', label: 'Culture', emoji: '🎨', color: '#8b5cf6' }
	];

	function getScorePercentage(value) {
		// Assuming scores range from 0 to 2000
		return Math.min(100, Math.max(0, (value / 2000) * 100));
	}
</script>

<div class="scores-grid">
	{#each scoreCategories as category}
		<div class="score-item">
			<div style="display: flex; justify-content: space-between; align-items: center; margin-bottom: 0.5rem;">
				<span style="font-size: 0.875rem; font-weight: 500;">
					{category.emoji} {category.label}
				</span>
				<span style="font-size: 0.875rem; font-weight: 600; color: {category.color};">
					{scores[category.key] || 0}
				</span>
			</div>
			<div class="progress-bar">
				<div 
					class="progress-fill" 
					style="width: {getScorePercentage(scores[category.key] || 0)}%; background-color: {category.color};"
				></div>
			</div>
		</div>
	{/each}
</div>

<style>
	.scores-grid {
		display: grid;
		gap: 1rem;
	}

	.score-item {
		padding: 0.75rem;
		background: var(--bg-color);
		border-radius: 6px;
	}

	.progress-bar {
		height: 8px;
		background: #e5e7eb;
		border-radius: 4px;
		overflow: hidden;
	}

	.progress-fill {
		height: 100%;
		transition: width 0.3s ease;
		border-radius: 4px;
	}
</style>
