
document.addEventListener("DOMContentLoaded", function () {

    // Chart colours come from the theme variables in style.css
    const theme = getComputedStyle(document.documentElement);
    const color = name => theme.getPropertyValue(name).trim();
    Chart.defaults.font.family = getComputedStyle(document.body).fontFamily;
    Chart.defaults.color = color("--muted");

    // Income vs. Expenses chart
    const chartElement = document.getElementById("chart-data");

    if (chartElement) {
        const chartData = JSON.parse(chartElement.textContent);
        const ctx = document.getElementById("incomeExpenseChart");

        new Chart(ctx, {
            type: "bar",
            data: {
                labels: ["Finances"],
                datasets: [
                    {
                        label: "Income",
                        data: [chartData.income],
                        backgroundColor: color("--primary")
                    },
                    {
                        label: "Expenses",
                        data: [chartData.expenses],
                        backgroundColor: color("--bad")
                    }
                ]
            },
            options: {
                responsive: true,
                maintainAspectRatio: false,
                plugins: {
                    legend: {
                        position: "top"
                    }
                },
                scales: {
                    y: {
                        beginAtZero: true,
                        title: {
                            display: true,
                            text: "Amount (" + chartElement.dataset.currency + ")"
                        }
                    }
                }
            }
        });
    }

    // Spending by Category chart
    const categoryElement = document.getElementById("category-chart-data");

    if (categoryElement) {
        const categoryData = JSON.parse(categoryElement.textContent);
        const categoryCtx = document.getElementById("categoryChart");

        new Chart(categoryCtx, {
            type: "doughnut",
            data: {
                labels: categoryData.labels,
                datasets: [
                    {
                        label: "Expenses",
                        data: categoryData.values,
                        backgroundColor: color("--chart").split(",").map(c => c.trim()),
                        borderWidth: 1
                    }
                ]
            },
            options: {
                responsive: true,
                maintainAspectRatio: false,
                plugins: {
                    legend: {
                        position: "bottom"
                    }
                }
            }
        });
    }

    // Monthly Spending chart
    const monthlyElement = document.getElementById("monthly-chart-data");

    if (monthlyElement) {
        const monthlyData = JSON.parse(monthlyElement.textContent);
        const monthlyCtx = document.getElementById("monthlySpendingChart");

        new Chart(monthlyCtx, {
            type: "line",
            data: {
                labels: monthlyData.labels,
                datasets: [
                    {
                        label: "Monthly Expenses",
                        data: monthlyData.values,
                        borderColor: color("--primary"),
                        backgroundColor: color("--primary") + "26",
                        borderWidth: 2,
                        tension: 0.3,
                        fill: true
                    }
                ]
            },
            options: {
                responsive: true,
                maintainAspectRatio: false,
                plugins: {
                    legend: {
                        position: "top"
                    }
                },
                scales: {
                    y: {
                        beginAtZero: true,
                        title: {
                            display: true,
                            text: "Amount (" + monthlyElement.dataset.currency + ")"
                        }
                    },
                    x: {
                        title: {
                            display: true,
                            text: "Month"
                        }
                    }
                }
            }
        });
    }

});
