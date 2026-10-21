document.getElementById('waterBtn').addEventListener('click', async () => {
    const userId = localStorage.getItem('user_id');
    if (!userId) {
        alert('Vui lòng đăng nhập để chăm sóc cây!');
        return;
    }

    const response = await fetch('/api/garden/water', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ user_id: parseInt(userId) })
    });

    if (response.ok) {
        const result = await response.json();
        document.getElementById('plantLevel').innerText = result.plant_level;
        alert('Tưới cây thành công!');
    }
});