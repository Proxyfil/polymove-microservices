<script>

	export let studentId;

	let notifications = [];
	let loading = true;
	let error = null;
	let markingRead = null;

	async function fetchNotifications() {
		if (!studentId) return;

		loading = true;
		error = null;

		try {
			const response = await fetch(`/api/students/${studentId}/notifications`);
			if (!response.ok) throw new Error('Failed to fetch notifications');

			const data = await response.json();
			notifications = data.notifications || [];
		} catch (err) {
			error = err.message;
		} finally {
			loading = false;
		}
	}

	async function markAsRead(notificationId) {
		markingRead = notificationId;
		try {
			const response = await fetch(`/api/notifications/${notificationId}/read`, {
				method: 'PUT'
			});
			if (!response.ok) throw new Error('Failed to mark notification as read');

			notifications = notifications.map((notification) =>
				notification.id === notificationId ? { ...notification, read: true } : notification
			);
		} catch (err) {
			error = err.message;
		} finally {
			markingRead = null;
		}
	}

	$: if (studentId) {
		fetchNotifications();
	}

	$: unreadCount = notifications.filter((notification) => !notification.read).length;
</script>

<div>
	<div style="display: flex; justify-content: space-between; align-items: center; margin-bottom: 1rem;">
		<h2>🔔 Notification Center</h2>
		<button class="btn btn-primary" on:click={fetchNotifications} disabled={loading}>
			{loading ? 'Refreshing...' : 'Refresh'}
		</button>
	</div>

	<div class="card" style="margin-bottom: 1.5rem;">
		<p class="text-secondary">
			Unread notifications: <strong>{unreadCount}</strong>
		</p>
	</div>

	{#if loading}
		<div class="card" style="text-align: center; padding: 2rem;">
			<p style="color: var(--text-secondary);">Loading notifications...</p>
		</div>
	{:else if error}
		<div class="card" style="background: #fee2e2; color: #991b1b;">
			<p><strong>Error:</strong> {error}</p>
		</div>
	{:else if notifications.length === 0}
		<div class="card" style="text-align: center; padding: 2rem;">
			<p style="color: var(--text-secondary);">No notifications yet.</p>
		</div>
	{:else}
		<div class="grid" style="gap: 1rem;">
			{#each notifications as notification (notification.id)}
				<div
					class="card"
					style="border-left: 4px solid {notification.read ? '#d1d5db' : 'var(--primary-color)'};"
				>
					<div style="display: flex; justify-content: space-between; align-items: start; gap: 1rem;">
						<div style="flex: 1;">
							<p style="font-weight: 600; margin-bottom: 0.5rem;">{notification.message}</p>
							<p class="text-secondary">Offer ID: {notification.offerId}</p>
							<p class="text-secondary">Created: {new Date(notification.createdAt).toLocaleString()}</p>
						</div>
						<div>
							{#if notification.read}
								<span class="badge badge-info">Read</span>
							{:else}
								<button
									class="btn btn-success"
									on:click={() => markAsRead(notification.id)}
									disabled={markingRead === notification.id}
								>
									{markingRead === notification.id ? 'Updating...' : 'Mark as Read'}
								</button>
							{/if}
						</div>
					</div>
				</div>
			{/each}
		</div>
	{/if}
</div>
