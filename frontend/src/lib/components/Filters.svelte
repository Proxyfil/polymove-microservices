<script>
	import { createEventDispatcher } from 'svelte';

	const dispatch = createEventDispatcher();

	let city = '';
	let domain = '';
	let limit = 20;

	const domains = [
		'All Domains',
		'Computer Science',
		'Engineering',
		'Business',
		'Medicine',
		'Law'
	];

	function handleSubmit() {
		dispatch('change', {
			city: city.trim(),
			domain: domain === 'All Domains' ? '' : domain,
			limit: parseInt(limit)
		});
	}
</script>

<div class="card" style="margin-bottom: 2rem;">
	<h3 style="margin-bottom: 1rem;">🔍 Filters</h3>
	
	<div style="display: grid; grid-template-columns: repeat(auto-fit, minmax(200px, 1fr)); gap: 1rem; margin-bottom: 1rem;">
		<div>
			<label style="display: block; margin-bottom: 0.5rem; font-size: 0.875rem; font-weight: 500;">
				City
			</label>
			<input
				type="text"
				bind:value={city}
				placeholder="e.g., Paris"
				on:input={handleSubmit}
			/>
		</div>

		<div>
			<label style="display: block; margin-bottom: 0.5rem; font-size: 0.875rem; font-weight: 500;">
				Domain
			</label>
			<select bind:value={domain} on:change={handleSubmit}>
				{#each domains as d}
					<option value={d}>{d}</option>
				{/each}
			</select>
		</div>

		<div>
			<label style="display: block; margin-bottom: 0.5rem; font-size: 0.875rem; font-weight: 500;">
				Limit
			</label>
			<input
				type="number"
				bind:value={limit}
				min="1"
				max="100"
				on:input={handleSubmit}
			/>
		</div>
	</div>
</div>
