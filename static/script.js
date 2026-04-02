function goCustomers() {
    alert("Customers page coming next 🚀");
}

// CHART
window.onload = function () {

    let users = parseInt(document.getElementById("users").innerText);
    let revenue = parseInt(document.getElementById("revenue").innerText);

    new Chart(document.getElementById("chart"), {
        type: 'bar',
        data: {
            labels: ["Customers", "Revenue"],
            datasets: [{
                label: "Overview",
                data: [users, revenue]
            }]
        }
    });

};