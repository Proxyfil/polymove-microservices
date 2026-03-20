<script>
	import { onMount } from 'svelte';
	import { writable } from 'svelte/store';
	import StudentLogin from '$lib/components/StudentLogin.svelte';
	import RecommendedOffers from '$lib/components/RecommendedOffers.svelte';
	import NotificationCenter from '$lib/components/NotificationCenter.svelte';

	const studentId = writable(null);
	let student = null;
	let loading = false;

	onMount(() => {
		// Check if student ID is in localStorage
		const savedStudentId = localStorage.getItem('studentId');
		if (savedStudentId) {
			$studentId = parseInt(savedStudentId);
			loadStudent($studentId);
		}
	});

	async function loadStudent(id) {
		loading = true;
		try {
			const response = await fetch(`/api/student/${id}`);
			if (response.ok) {
				student = await response.json();
			}
		} catch (err) {
			console.error('Failed to load student:', err);
		} finally {
			loading = false;
		}
	}

	function handleLogin(event) {
		const id = event.detail;
		$studentId = id;
		localStorage.setItem('studentId', id);
		loadStudent(id);
	}

	function handleLogout() {
		$studentId = null;
		student = null;
		localStorage.removeItem('studentId');
	}
</script>

<svelte:head>
	<title>Student Dashboard - PolyMove</title>
</svelte:head>

<div>
	<h1>👤 Student Dashboard</h1>

	{#if loading}
		<div class="card" style="text-align: center; padding: 3rem;">
			<p style="color: var(--text-secondary);">Loading...</p>
		</div>
	{:else if !$studentId || !student}
		<StudentLogin on:login={handleLogin} />
	{:else}
		<div class="card" style="margin-bottom: 2rem;">
			<div style="display: flex; justify-content: space-between; align-items: start;">
				<div>
					<h2 style="margin-bottom: 0.5rem;">
						{student.firstname} {student.name}
					</h2>
					<p class="text-secondary">
						<strong>Domain:</strong> {student.domain}
					</p>
					<p class="text-secondary">
						<strong>Student ID:</strong> {student.id}
					</p>
				</div>
				<div style="display: flex; gap: 0.75rem;">
					<a class="btn btn-primary" href="/dashboard/settings">Preferences</a>
					<button class="btn btn-danger" on:click={handleLogout}>
						Logout
					</button>
				</div>
			</div>
		</div>

		<NotificationCenter studentId={$studentId} />

		<RecommendedOffers studentId={$studentId} />
	{/if}
</div>
