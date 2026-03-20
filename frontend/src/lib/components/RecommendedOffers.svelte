<script>
	import { onMount } from 'svelte';
	import OfferCard from './OfferCard.svelte';

	export let studentId;

	let offers = [];
	let loading = true;
	let error = null;
	let sortBy = '';
	let limit = 10;
	let applying = null;
	let applicationResult = null;

	const sortOptions = [
		{ value: '', label: 'Default Order' },
		{ value: 'safety', label: 'Safety Score' },
		{ value: 'economy', label: 'Economy Score' },
		{ value: 'quality_of_life', label: 'Quality of Life' },
		{ value: 'culture', label: 'Culture Score' }
	];

	async function fetchRecommendations() {
		loading = true;
		error = null;
		
		try {
			const params = new URLSearchParams();
			params.append('limit', limit);
			if (sortBy) params.append('sort_by', sortBy);

			const response = await fetch(`/api/students/${studentId}/recommended-offers?${params}`);
			if (!response.ok) throw new Error('Failed to fetch recommendations');
			
			const data = await response.json();
			offers = data.offers || [];
		} catch (err) {
			error = err.message;
		} finally {
			loading = false;
		}
	}

	async function handleApply(offer) {
		applying = offer.id;
		applicationResult = null;

		try {
			const response = await fetch('/api/internship', {
				method: 'POST',
				headers: {
					'Content-Type': 'application/json'
				},
				body: JSON.stringify({
					student_id: studentId,
					offer_id: offer.id
				})
			});

			const result = await response.json();
			applicationResult = {
				offer: offer,
				...result
			};

			// Scroll to result
			setTimeout(() => {
				document.getElementById('application-result')?.scrollIntoView({ behavior: 'smooth' });
			}, 100);
		} catch (err) {
			applicationResult = {
				offer: offer,
				status: 'error',
				message: 'Failed to submit application. Please try again.'
			};
		} finally {
			applying = null;
		}
	}

	onMount(() => {
		fetchRecommendations();
	});

	$: if (sortBy !== undefined || limit !== undefined) {
		fetchRecommendations();
	}
</script>

<div>
	<div style="display: flex; justify-content: space-between; align-items: center; margin-bottom: 1.5rem;">
		<h2>🎯 Recommended Offers</h2>
	</div>

	<div class="card" style="margin-bottom: 2rem;">
		<div style="display: grid; grid-template-columns: repeat(auto-fit, minmax(250px, 1fr)); gap: 1rem;">
			<div>
				<label style="display: block; margin-bottom: 0.5rem; font-size: 0.875rem; font-weight: 500;">
					Sort By
				</label>
				<select bind:value={sortBy}>
					{#each sortOptions as option}
						<option value={option.value}>{option.label}</option>
					{/each}
				</select>
			</div>

			<div>
				<label style="display: block; margin-bottom: 0.5rem; font-size: 0.875rem; font-weight: 500;">
					Number of Offers
				</label>
				<input type="number" bind:value={limit} min="1" max="50" />
			</div>
		</div>
	</div>

	{#if applicationResult}
		<div 
			id="application-result"
			class="card" 
			style="background: {applicationResult.status === 'approved' ? '#d1fae5' : '#fee2e2'}; 
				   color: {applicationResult.status === 'approved' ? '#065f46' : '#991b1b'};
				   margin-bottom: 2rem;"
		>
			<h3 style="margin-bottom: 0.5rem;">
				{applicationResult.status === 'approved' ? '✅ Application Approved!' : '❌ Application Rejected'}
			</h3>
			<p style="margin-bottom: 0.5rem;">
				<strong>Offer:</strong> {applicationResult.offer.title}
			</p>
			<p>{applicationResult.message}</p>
		</div>
	{/if}

	{#if loading}
		<div class="card" style="text-align: center; padding: 3rem;">
			<p style="color: var(--text-secondary);">Loading recommendations...</p>
		</div>
	{:else if error}
		<div class="card" style="background: #fee2e2; color: #991b1b; padding: 1rem;">
			<p><strong>Error:</strong> {error}</p>
		</div>
	{:else if offers.length === 0}
		<div class="card" style="text-align: center; padding: 3rem;">
			<p style="color: var(--text-secondary);">No offers match your profile. Check back later!</p>
		</div>
	{:else}
		<div style="margin-bottom: 1rem;">
			<p class="text-secondary">
				Found {offers.length} personalized offer{offers.length !== 1 ? 's' : ''} for you
			</p>
		</div>
		
		<div class="grid grid-2">
			{#each offers as offer (offer.id)}
				<OfferCard 
					{offer} 
					showApplyButton={true}
					onApply={handleApply}
					applying={applying === offer.id}
				/>
			{/each}
		</div>
	{/if}
</div>
