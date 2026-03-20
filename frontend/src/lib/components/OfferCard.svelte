<script>
	import CityScores from './CityScores.svelte';
	import CityNews from './CityNews.svelte';
	
	export let offer;
	export let showApplyButton = false;
	export let onApply = null;
	export let applying = false;

	function formatDate(dateString) {
		if (!dateString) return 'N/A';
		return new Date(dateString).toLocaleDateString('en-US', { 
			year: 'numeric', 
			month: 'short', 
			day: 'numeric' 
		});
	}

	function formatSalary(salary) {
		if (!salary) return 'N/A';
		return `€${salary.toLocaleString()}/month`;
	}
</script>

<div class="card offer-card">
	<div style="display: flex; justify-content: space-between; align-items: start; margin-bottom: 1rem;">
		<div style="flex: 1;">
			<h3 style="margin-bottom: 0.5rem;">{offer.title}</h3>
			<div style="display: flex; gap: 0.5rem; margin-bottom: 0.5rem; flex-wrap: wrap;">
				<span class="badge badge-info">📍 {offer.city}</span>
				<span class="badge badge-info">🎓 {offer.domain}</span>
			</div>
		</div>
		{#if showApplyButton && onApply}
			<button 
				class="btn btn-success" 
				on:click={() => onApply(offer)}
				disabled={applying}
			>
				{applying ? 'Applying...' : 'Apply'}
			</button>
		{/if}
	</div>

	<div style="margin-bottom: 1rem;">
		<p class="text-secondary" style="margin-bottom: 0.25rem;">
			<strong>💰 Salary:</strong> {formatSalary(offer.salary)}
		</p>
		<p class="text-secondary" style="margin-bottom: 0.25rem;">
			<strong>📅 Period:</strong> {formatDate(offer.startDate)} - {formatDate(offer.endDate)}
		</p>
		{#if offer.link}
			<p class="text-secondary">
				<strong>🔗 Link:</strong> 
				<a href={offer.link} target="_blank" rel="noopener noreferrer" style="color: var(--primary-color);">
					View Details
				</a>
			</p>
		{/if}
	</div>

	{#if offer.cityScore}
		<div style="margin-top: 1.5rem; padding-top: 1.5rem; border-top: 1px solid var(--border-color);">
			<h4 style="margin-bottom: 1rem; font-size: 1rem;">📊 City Intelligence</h4>
			<CityScores scores={offer.cityScore} />
		</div>
	{/if}

	{#if offer.cityNews && offer.cityNews.length > 0}
		<div style="margin-top: 1.5rem; padding-top: 1.5rem; border-top: 1px solid var(--border-color);">
			<h4 style="margin-bottom: 1rem; font-size: 1rem;">📰 Latest News</h4>
			<CityNews news={offer.cityNews} />
		</div>
	{/if}
</div>

<style>
	.offer-card {
		transition: transform 0.2s, box-shadow 0.2s;
	}

	.offer-card:hover {
		transform: translateY(-2px);
		box-shadow: 0 4px 6px rgba(0, 0, 0, 0.1);
	}
</style>
