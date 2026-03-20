<script>
	import { onMount } from 'svelte';
	import OfferCard from '$lib/components/OfferCard.svelte';
	import Filters from '$lib/components/Filters.svelte';

	let offers = [];
	let loading = true;
	let error = null;
	let filters = { city: '', domain: '', limit: 20 };

	async function fetchOffers() {
		loading = true;
		error = null;
		
		try {
			const params = new URLSearchParams();
			if (filters.city) params.append('city', filters.city);
			if (filters.domain) params.append('domain', filters.domain);
			params.append('limit', filters.limit);

			const response = await fetch(`/api/offer?${params}`);
			if (!response.ok) throw new Error('Failed to fetch offers');
			
			const data = await response.json();
			offers = data.offers || [];
		} catch (err) {
			error = err.message;
		} finally {
			loading = false;
		}
	}

	onMount(() => {
		fetchOffers();
	});

	function handleFilterChange(event) {
		filters = event.detail;
		fetchOffers();
	}
</script>

<svelte:head>
	<title>Offers Explorer - PolyMove</title>
</svelte:head>

<div>
	<h1>🌍 Internship Offers Explorer</h1>
	
	<Filters on:change={handleFilterChange} />

	{#if loading}
		<div class="card" style="text-align: center; padding: 3rem;">
			<p style="color: var(--text-secondary);">Loading offers...</p>
		</div>
	{:else if error}
		<div class="card" style="background: #fee2e2; color: #991b1b; padding: 1rem;">
			<p><strong>Error:</strong> {error}</p>
		</div>
	{:else if offers.length === 0}
		<div class="card" style="text-align: center; padding: 3rem;">
			<p style="color: var(--text-secondary);">No offers found. Try adjusting your filters.</p>
		</div>
	{:else}
		<div style="margin-bottom: 1rem;">
			<p class="text-secondary">Found {offers.length} offer{offers.length !== 1 ? 's' : ''}</p>
		</div>
		
		<div class="grid grid-2">
			{#each offers as offer (offer.id)}
				<OfferCard {offer} />
			{/each}
		</div>
	{/if}
</div>
