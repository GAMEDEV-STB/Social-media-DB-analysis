
const postCtx = document.getElementById('postChart');
const chartColors = ['#7668e8', '#42b8a5', '#f3a65b'];
const sharedChartOptions = {
    responsive: true,
    maintainAspectRatio: false,
    plugins: {
        legend: {
            position: 'bottom',
            labels: {
                usePointStyle: true,
                pointStyle: 'circle',
                boxWidth: 7,
                boxHeight: 7,
                padding: 20,
                color: '#777d93',
                font: { family: 'DM Sans', size: 11 }
            }
        },
        tooltip: {
            backgroundColor: '#20223a',
            padding: 11,
            cornerRadius: 9,
            titleFont: { family: 'DM Sans', weight: '600' },
            bodyFont: { family: 'DM Sans' }
        }
    }
};
const axisOptions = {
    x: {
        grid: { display: false },
        border: { display: false },
        ticks: { color: '#9297aa', font: { family: 'DM Sans', size: 10 }, maxRotation: 0 }
    },
    y: {
        beginAtZero: true,
        grid: { color: '#f0f1f6', drawBorder: false },
        border: { display: false },
        ticks: { color: '#9297aa', precision: 0, font: { family: 'DM Sans', size: 10 } }
    }
};

new Chart(postCtx, {
    type: 'bar',
    data: {
        labels: postLabels,
        datasets: [
            {
                label: 'Likes',
                data: postLikes,
                backgroundColor: chartColors[0],
                borderRadius: 5,
                maxBarThickness: 26
            },
            {
                label: 'Comments',
                data: postComments,
                backgroundColor: chartColors[1],
                borderRadius: 5,
                maxBarThickness: 26
            },
            {
                label: 'Shares',
                data: postShares,
                backgroundColor: chartColors[2],
                borderRadius: 5,
                maxBarThickness: 26
            }
        ]
    },
    options: {
        ...sharedChartOptions,
        scales: axisOptions
    }
});

// Second chart: Post comparison
const comparisonCtx = document.getElementById('comparisonChart');

new Chart(comparisonCtx, {
    type: 'line',
    data: {
        labels: postLabels,
        datasets: [
            {
                label: 'Likes',
                data: postLikes,
                borderColor: chartColors[0],
                backgroundColor: chartColors[0],
                pointRadius: 3,
                pointHoverRadius: 5,
                tension: 0.35
            },
            {
                label: 'Comments',
                data: postComments,
                borderColor: chartColors[1],
                backgroundColor: chartColors[1],
                pointRadius: 3,
                pointHoverRadius: 5,
                tension: 0.35
            },
            {
                label: 'Shares',
                data: postShares,
                borderColor: chartColors[2],
                backgroundColor: chartColors[2],
                pointRadius: 3,
                pointHoverRadius: 5,
                tension: 0.35
            }
        ]
    },
    options: {
        ...sharedChartOptions,
        scales: axisOptions
    }
});

// Third chart: Overall engagement
const engagementCtx = document.getElementById('engagementChart');

new Chart(engagementCtx, {
    type: 'doughnut',
    data: {
        labels: ['Likes', 'Comments', 'Shares'],
        datasets: [{
            data: [totalLikes, totalComments, totalShares],
            backgroundColor: chartColors,
            borderWidth: 0,
            hoverOffset: 5
        }]
    },
    options: {
        ...sharedChartOptions,
        cutout: '68%'
    }
});
// Search posts
const postSearch = document.getElementById('postSearch');
const postsTable = document.getElementById('postsTable');

postSearch.addEventListener('input', function () {
    const searchText = postSearch.value.toLowerCase();
    const rows = postsTable.querySelectorAll('tr');

    rows.forEach((row, index) => {
        if (index === 0) return;

        const postText = row.cells[0].textContent.toLowerCase();

        if (postText.includes(searchText)) {
            row.style.display = '';
        } else {
            row.style.display = 'none';
        }
    });
});
// Search users
const userSearch = document.getElementById('userSearch');
const usersTable = document.getElementById('usersTable');

userSearch.addEventListener('input', function () {
    const searchText = userSearch.value.toLowerCase();
    const rows = usersTable.querySelectorAll('tr');

    rows.forEach((row, index) => {
        if (index === 0) return;

        const userText = row.textContent.toLowerCase();

        if (userText.includes(searchText)) {
            row.style.display = '';
        } else {
            row.style.display = 'none';
        }
    });
});



// Search and Filter Posts Together
const postSearchInput = document.getElementById('postSearch');
const likesFilterInput = document.getElementById('likesFilter');
const postTableRows = document.querySelectorAll('#postsTable tr');

function filterPosts() {
    const searchText = postSearchInput.value.toLowerCase();
    const minLikes = likesFilterInput.value === ''
        ? 0
        : Number(likesFilterInput.value);

    postTableRows.forEach((row, index) => {
        if (index === 0) return;

        const postText = row.cells[0].textContent.toLowerCase();
        const likes = Number(row.cells[1].textContent);

        const matchesSearch = postText.includes(searchText);
        const matchesLikes = likes >= minLikes;

        if (matchesSearch && matchesLikes) {
            row.style.display = '';
        } else {
            row.style.display = 'none';
        }
    });
}

postSearchInput.addEventListener('input', filterPosts);
likesFilterInput.addEventListener('input', filterPosts);
