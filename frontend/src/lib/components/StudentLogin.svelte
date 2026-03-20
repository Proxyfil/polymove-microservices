<script>
	import { createEventDispatcher } from 'svelte';

	const dispatch = createEventDispatcher();

	let studentId = '';
	let error = null;
	let loading = false;

	async function handleSubmit() {
		error = null;
		
		if (!studentId || isNaN(parseInt(studentId))) {
			error = 'Please enter a valid student ID';
			return;
		}

		loading = true;

		try {
			const response = await fetch(`/api/student/${studentId}`);
			
			if (response.status === 404) {
				error = 'Student not found. Please check your ID.';
				loading = false;
				return;
			}

			if (!response.ok) {
				throw new Error('Failed to load student');
			}

			const student = await response.json();
			if (student.error) {
				error = 'Student not found. Please check your ID.';
				loading = false;
				return;
			}

			dispatch('login', parseInt(studentId));
		} catch (err) {
			error = 'Failed to connect to server. Please try again.';
		} finally {
			loading = false;
		}
	}
</script>

<div class="card" style="max-width: 500px; margin: 0 auto;">
	<h2 style="text-align: center; margin-bottom: 1.5rem;">🔐 Student Login</h2>
	
	<form on:submit|preventDefault={handleSubmit}>
		<div style="margin-bottom: 1rem;">
			<label style="display: block; margin-bottom: 0.5rem; font-size: 0.875rem; font-weight: 500;">
				Student ID
			</label>
			<input
				type="number"
				bind:value={studentId}
				placeholder="Enter your student ID"
				required
				style="font-size: 1rem;"
			/>
		</div>

		{#if error}
			<div style="background: #fee2e2; color: #991b1b; padding: 0.75rem; border-radius: 6px; margin-bottom: 1rem; font-size: 0.875rem;">
				{error}
			</div>
		{/if}

		<button type="submit" class="btn btn-primary" style="width: 100%;" disabled={loading}>
			{loading ? 'Logging in...' : 'Login'}
		</button>
	</form>

	<div style="margin-top: 1.5rem; padding-top: 1.5rem; border-top: 1px solid var(--border-color);">
		<p class="text-secondary" style="font-size: 0.875rem; text-align: center;">
			Don't have an account? Contact your administrator.
		</p>
	</div>
</div>
