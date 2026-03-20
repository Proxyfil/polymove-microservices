<script>

	export let studentId;
	export let student = null;

	let loading = true;
	let saving = false;
	let deleting = false;
	let error = null;
	let successMessage = null;
	let subscriberExists = false;

	let form = {
		domain: '',
		channel: 'email',
		contact: '',
		enabled: true
	};

	function applyDefaults() {
		form = {
			domain: student?.domain || '',
			channel: 'email',
			contact: student ? `${student.firstname} ${student.name}`.trim() : '',
			enabled: true
		};
	}

	async function fetchPreferences() {
		if (!studentId) return;

		loading = true;
		error = null;
		successMessage = null;

		try {
			const response = await fetch(`/laposte-api/subscribers/${studentId}`);

			if (response.status === 404) {
				subscriberExists = false;
				applyDefaults();
				return;
			}

			if (!response.ok) {
				throw new Error('Failed to fetch La Poste preferences');
			}

			const data = await response.json();
			subscriberExists = true;
			form = {
				domain: data.domain || student?.domain || '',
				channel: data.channel || 'email',
				contact: data.contact || '',
				enabled: typeof data.enabled === 'boolean' ? data.enabled : true
			};
		} catch (err) {
			error = err.message;
		} finally {
			loading = false;
		}
	}

	async function savePreferences() {
		saving = true;
		error = null;
		successMessage = null;

		try {
			const response = await fetch(`/laposte-api/subscribers/${studentId}`, {
				method: 'PUT',
				headers: {
					'Content-Type': 'application/json'
				},
				body: JSON.stringify(form)
			});

			if (response.status === 404) {
				subscriberExists = false;
				throw new Error('No subscriber found for this student. Create the student through Polytech first.');
			}

			if (!response.ok) {
				throw new Error('Failed to update preferences');
			}

			subscriberExists = true;
			successMessage = 'Preferences updated successfully.';
		} catch (err) {
			error = err.message;
		} finally {
			saving = false;
		}
	}

	async function unsubscribe() {
		deleting = true;
		error = null;
		successMessage = null;

		try {
			const response = await fetch(`/laposte-api/subscribers/${studentId}`, {
				method: 'DELETE'
			});

			if (response.status === 404) {
				subscriberExists = false;
				successMessage = 'Already unsubscribed.';
				return;
			}

			if (!response.ok) {
				throw new Error('Failed to unsubscribe');
			}

			subscriberExists = false;
			successMessage = 'You have been unsubscribed from La Poste notifications.';
			applyDefaults();
		} catch (err) {
			error = err.message;
		} finally {
			deleting = false;
		}
	}

	$: if (studentId) {
		applyDefaults();
		fetchPreferences();
	}
</script>

<div>
	<div style="display: flex; justify-content: space-between; align-items: center; margin-bottom: 1rem;">
		<h2>📬 La Poste Preferences</h2>
		<button class="btn btn-primary" on:click={fetchPreferences} disabled={loading}>
			{loading ? 'Refreshing...' : 'Refresh'}
		</button>
	</div>

	{#if loading}
		<div class="card" style="text-align: center; padding: 2rem;">
			<p style="color: var(--text-secondary);">Loading preferences...</p>
		</div>
	{:else}
		{#if !subscriberExists}
			<div class="card" style="background: #fff7ed; color: #9a3412; margin-bottom: 1rem;">
				<p>
					No La Poste subscriber was found for this student. The profile may have been unsubscribed.
				</p>
			</div>
		{/if}

		{#if error}
			<div class="card" style="background: #fee2e2; color: #991b1b; margin-bottom: 1rem;">
				<p><strong>Error:</strong> {error}</p>
			</div>
		{/if}

		{#if successMessage}
			<div class="card" style="background: #d1fae5; color: #065f46; margin-bottom: 1rem;">
				<p>{successMessage}</p>
			</div>
		{/if}

		<div class="card">
			<div style="display: grid; gap: 1rem;">
				<div>
					<label for="domain" style="display: block; margin-bottom: 0.5rem; font-size: 0.875rem; font-weight: 500;">Domain</label>
					<input id="domain" type="text" bind:value={form.domain} />
				</div>

				<div>
					<label for="channel" style="display: block; margin-bottom: 0.5rem; font-size: 0.875rem; font-weight: 500;">Channel</label>
					<select id="channel" bind:value={form.channel}>
						<option value="email">Email</option>
						<option value="discord">Discord</option>
					</select>
				</div>

				<div>
					<label for="contact" style="display: block; margin-bottom: 0.5rem; font-size: 0.875rem; font-weight: 500;">Contact</label>
					<input id="contact" type="text" bind:value={form.contact} placeholder="email or discord username" />
				</div>

				<label style="display: flex; align-items: center; gap: 0.5rem; cursor: pointer;">
					<input style="width: auto;" type="checkbox" bind:checked={form.enabled} />
					Enable notifications
				</label>
			</div>

			<div style="display: flex; gap: 0.75rem; margin-top: 1.5rem; flex-wrap: wrap;">
				<button class="btn btn-success" on:click={savePreferences} disabled={saving || deleting}>
					{saving ? 'Saving...' : 'Save Preferences'}
				</button>
				<button class="btn btn-danger" on:click={unsubscribe} disabled={deleting || saving}>
					{deleting ? 'Unsubscribing...' : 'Unsubscribe'}
				</button>
			</div>
		</div>
	{/if}
</div>
