// Constants and State
const GATEWAY_URL = ""; // Relative paths will go through Nginx port 8000
let schedules = [];
let selectedSchedule = null;
let selectedSeats = [];
let pollingInterval = null;

// DOM Elements
const scheduleList = document.getElementById("schedule-list");
const seatSelectionCard = document.getElementById("seat-selection-card");
const seatsGrid = document.getElementById("seats-grid");
const bookingFormCard = document.getElementById("booking-form-card");
const bookingForm = document.getElementById("booking-form");
const customerNameInput = document.getElementById("customer_name");
const summarySeats = document.getElementById("summary-seats");
const summaryPrice = document.getElementById("summary-price");
const logsContainer = document.getElementById("logs-container");
const btnClearLogs = document.getElementById("btn-clear-logs");
const seatFilterSchedule = document.getElementById("seat-filter-schedule");

// Flow Diagram Nodes
const nodes = {
    nginx: document.getElementById("node-nginx"),
    booking: document.getElementById("node-booking"),
    router: document.getElementById("node-router"),
    payment: document.getElementById("node-payment"),
    fanout: document.getElementById("node-fanout"),
    seat: document.getElementById("node-seat"),
    notification: document.getElementById("node-notification")
};

// Initialize
document.addEventListener("DOMContentLoaded", () => {
    loadSchedules();
    loadDatabases();
    
    // Tab switching
    document.querySelectorAll(".tab-btn").forEach(btn => {
        btn.addEventListener("click", () => {
            document.querySelectorAll(".tab-btn").forEach(b => b.classList.remove("active"));
            document.querySelectorAll(".tab-content").forEach(c => c.classList.remove("active"));
            
            btn.classList.add("active");
            document.getElementById(btn.dataset.tab).classList.add("active");
        });
    });

    // Seat filter changes
    seatFilterSchedule.addEventListener("change", loadSeatsTable);

    // Form submit
    bookingForm.addEventListener("submit", handleBookingSubmit);

    // Clear logs
    btnClearLogs.addEventListener("click", () => {
        logsContainer.innerHTML = '<p class="log-entry system-log">[*] Log cleared.</p>';
    });

    // Close XML Modal
    document.querySelector(".close-modal").addEventListener("click", () => {
        document.getElementById("xml-modal").style.display = "none";
    });
    window.onclick = (event) => {
        const modal = document.getElementById("xml-modal");
        if (event.target == modal) {
            modal.style.display = "none";
        }
    };
});

// Logs Helper
function addLog(message, type = "system-log") {
    const timestamp = new Date().toLocaleTimeString();
    const p = document.createElement("p");
    p.className = `log-entry ${type}`;
    p.innerHTML = `[${timestamp}] ${message}`;
    logsContainer.appendChild(p);
    logsContainer.scrollTop = logsContainer.scrollHeight;
}

// Flow Animation Helpers
function resetNodeColors() {
    Object.values(nodes).forEach(n => {
        n.classList.remove("active-route", "active-pending", "active-success");
    });
}

function highlightNode(nodeKey, state = "route") {
    if (nodes[nodeKey]) {
        nodes[nodeKey].classList.add(`active-${state}`);
    }
}

// Load Schedules
async function loadSchedules() {
    try {
        const res = await fetch("/schedules");
        schedules = await res.json();
        
        scheduleList.innerHTML = "";
        schedules.forEach(sched => {
            const card = document.createElement("div");
            card.className = "schedule-card";
            card.innerHTML = `
                <h3>${sched.movie_title}</h3>
                <div class="schedule-details">
                    <span>🎬 ${sched.studio}</span>
                    <span>🕒 ${new Date(sched.showtime).toLocaleString()}</span>
                    <span>💰 ${sched.base_price.toLocaleString("id-ID")} IDR</span>
                </div>
            `;
            
            card.addEventListener("click", () => selectSchedule(sched, card));
            scheduleList.appendChild(card);
        });
    } catch (err) {
        scheduleList.innerHTML = `<p class="error">Failed to load schedules. Is gateway running?</p>`;
        console.error(err);
    }
}

// Select Schedule
async function selectSchedule(sched, cardElement) {
    // UI update
    document.querySelectorAll(".schedule-card").forEach(c => c.classList.remove("selected"));
    cardElement.classList.add("selected");
    
    selectedSchedule = sched;
    selectedSeats = [];
    updateSummary();

    // Trigger visual gateway flow
    resetNodeColors();
    highlightNode("nginx", "route");
    addLog(`Selected schedule: ${sched.movie_title} (ID: ${sched.id}). Fetching seat layouts...`, "booking-log");

    // Load interactive seats layout
    await loadSeatsLayout(sched.id);

    // Display seat card
    seatSelectionCard.classList.remove("hidden");
    bookingFormCard.classList.remove("hidden");
}

// Load Seats Layout (Interactive Grid)
async function loadSeatsLayout(scheduleId) {
    try {
        const res = await fetch(`/seats?schedule_id=${scheduleId}`);
        const seats = await res.json();
        
        seatsGrid.innerHTML = "";
        
        // Render 6x6-like grid
        seats.forEach(seat => {
            const div = document.createElement("div");
            div.className = `seat ${seat.status.toLowerCase()}`;
            div.innerText = seat.seat_number;
            
            if (seat.status === "AVAILABLE") {
                div.addEventListener("click", () => toggleSeatSelection(seat, div));
            } else {
                div.classList.add("reserved");
            }
            seatsGrid.appendChild(div);
        });
    } catch (err) {
        seatsGrid.innerHTML = `<p>Error loading seats</p>`;
        console.error(err);
    }
}

// Toggle Seat Selection
function toggleSeatSelection(seat, seatElement) {
    const idx = selectedSeats.indexOf(seat.seat_number);
    if (idx > -1) {
        selectedSeats.splice(idx, 1);
        seatElement.classList.remove("selected");
    } else {
        selectedSeats.push(seat.seat_number);
        seatElement.classList.add("selected");
    }
    updateSummary();
}

// Update Summary Texts
function updateSummary() {
    if (selectedSeats.length === 0) {
        summarySeats.innerText = "-";
        summaryPrice.innerText = "0 IDR";
        return;
    }
    
    summarySeats.innerText = selectedSeats.join(", ");
    const total = selectedSeats.length * (selectedSchedule ? selectedSchedule.base_price : 0);
    summaryPrice.innerText = `${total.toLocaleString("id-ID")} IDR`;
}

// Handle Booking Form Submit
async function handleBookingSubmit(e) {
    e.preventDefault();
    if (!selectedSchedule) return;
    if (selectedSeats.length === 0) {
        alert("Please select at least one seat.");
        return;
    }

    const customerName = customerNameInput.value.trim();
    if (!customerName) return;

    // Start Flow visualization
    resetNodeColors();
    highlightNode("nginx", "route");
    highlightNode("booking", "route");
    
    addLog(`Creating booking request via Nginx Gateway for seats ${selectedSeats.join(", ")}...`, "booking-log");

    try {
        // Disable button
        const btn = document.getElementById("btn-submit-booking");
        btn.disabled = true;
        btn.innerText = "Processing EAI Message Flow...";

        const payload = {
            schedule_id: selectedSchedule.id,
            customer_name: customerName,
            seat_number: selectedSeats.join(",")
        };

        const res = await fetch("/bookings", {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify(payload)
        });

        const booking = await res.json();
        
        addLog(`[Booking Service] Booking created successfully. ID: ${booking.id}. Status: PENDING.`, "booking-log");
        addLog(`[Booking Service] Wrapped in CDM. Published event booking.created to RabbitMQ router queue.`, "router-log");

        // Start active flows visual simulation
        highlightNode("router", "route");

        // Reload DB states in background
        loadDatabases();
        
        // Start polling databases to capture RabbitMQ worker status transitions
        startLogPolling(booking.id, selectedSchedule.id);

    } catch (err) {
        addLog(`Error submitting booking: ${err}`, "booking-log");
        document.getElementById("btn-submit-booking").disabled = false;
        document.getElementById("btn-submit-booking").innerText = "Book Ticket Now";
    }
}

// Start Log Polling for Asynchronous updates
function startLogPolling(bookingId, scheduleId) {
    let steps = {
        bookingCreated: true,
        paymentPending: false,
        paymentSuccess: false,
        seatsReserved: false,
        notificationSent: false
    };

    if (pollingInterval) clearInterval(pollingInterval);

    pollingInterval = setInterval(async () => {
        try {
            // 1. Check booking status changes
            const bookRes = await fetch(`/bookings/${bookingId}`);
            const booking = await bookRes.json();
            
            // 2. Check payment database
            const payRes = await fetch("/payments");
            const payments = await payRes.json();
            const matchingPayment = payments.find(p => p.booking_id === bookingId);

            // 3. Check seats layout database
            const seatRes = await fetch(`/seats?schedule_id=${scheduleId}`);
            const seats = await seatRes.json();
            const seatsReserved = seats.filter(s => s.booking_id === bookingId && s.status === 'RESERVED');

            // 4. Check notifications
            const notifRes = await fetch("/notifications");
            const notifications = await notifRes.json();
            const matchingNotif = notifications.find(n => n.booking_id === bookingId);

            // Flow analysis
            if (matchingPayment && !steps.paymentPending) {
                steps.paymentPending = true;
                highlightNode("payment", "pending");
                addLog(`[Payment Service] Consumed booking.created from router queue. Logged payment: PENDING.`, "payment-log");
            }

            if (matchingPayment && matchingPayment.status === "SUCCESS" && !steps.paymentSuccess) {
                steps.paymentSuccess = true;
                highlightNode("payment", "success");
                addLog(`[Payment Service] Payment approved. Status: SUCCESS. Calling REST API to update Booking to PAID.`, "payment-log");
                addLog(`[Payment Service] Publishing event payment.success to RabbitMQ fanout exchange.`, "router-log");
                highlightNode("fanout", "success");
            }

            if (seatsReserved.length > 0 && !steps.seatsReserved) {
                steps.seatsReserved = true;
                highlightNode("seat", "success");
                addLog(`[Seat Mgmt Service] Consumed payment.success event via pub-sub branch. Reserved seats: ${selectedSeats.join(",")}.`, "seat-log");
            }

            if (matchingNotif && !steps.notificationSent) {
                steps.notificationSent = true;
                highlightNode("notification", "success");
                addLog(`[Notification Service] Consumed payment.success. Translated payload from JSON to Canonical XML.`, "notif-log");
                addLog(`[Notification Service] XML E-Ticket saved to database. Status: SENT.`, "notif-log");
            }

            // Reload DB views in tabs
            loadDatabases();

            // Check if workflow complete
            if (steps.paymentSuccess && steps.seatsReserved && steps.notificationSent) {
                clearInterval(pollingInterval);
                addLog(`[*] EAI End-to-End integration flow completed successfully!`, "system-log");
                
                // Re-enable form
                const btn = document.getElementById("btn-submit-booking");
                btn.disabled = false;
                btn.innerText = "Book Ticket Now";
                customerNameInput.value = "";
                
                // Reload active seat layouts
                loadSeatsLayout(scheduleId);
            }

        } catch (err) {
            console.error("Polling error: ", err);
        }
    }, 1000);
}

// Load databases tables data
function loadDatabases() {
    loadBookingsTable();
    loadPaymentsTable();
    loadSeatsTable();
    loadNotificationsTable();
}

async function loadBookingsTable() {
    try {
        const res = await fetch("/bookings");
        const data = await res.json();
        const tbody = document.getElementById("db-bookings-body");
        tbody.innerHTML = "";
        
        if (data.length === 0) {
            tbody.innerHTML = `<tr><td colspan="6" class="no-data">No bookings in DB</td></tr>`;
            return;
        }

        data.reverse().forEach(b => {
            const tr = document.createElement("tr");
            tr.innerHTML = `
                <td style="font-family: monospace;">${b.id.substring(0, 8)}...</td>
                <td>Schedule ${b.schedule_id}</td>
                <td>${b.customer_name}</td>
                <td>${b.seat_number}</td>
                <td>${b.total_price.toLocaleString("id-ID")} IDR</td>
                <td><span class="status-pill ${b.status.toLowerCase()}">${b.status}</span></td>
            `;
            tbody.appendChild(tr);
        });
    } catch(err) { console.error(err); }
}

async function loadPaymentsTable() {
    try {
        const res = await fetch("/payments");
        const data = await res.json();
        const tbody = document.getElementById("db-payments-body");
        tbody.innerHTML = "";
        
        if (data.length === 0) {
            tbody.innerHTML = `<tr><td colspan="5" class="no-data">No payments in DB</td></tr>`;
            return;
        }

        data.reverse().forEach(p => {
            const tr = document.createElement("tr");
            tr.innerHTML = `
                <td style="font-family: monospace;">${p.id.substring(0, 8)}...</td>
                <td style="font-family: monospace;">${p.booking_id.substring(0, 8)}...</td>
                <td>${p.amount.toLocaleString("id-ID")} IDR</td>
                <td><span class="status-pill ${p.status.toLowerCase()}">${p.status}</span></td>
                <td>${new Date(p.transaction_time).toLocaleTimeString()}</td>
            `;
            tbody.appendChild(tr);
        });
    } catch(err) { console.error(err); }
}

async function loadSeatsTable() {
    try {
        const scheduleId = seatFilterSchedule.value;
        const res = await fetch(`/seats?schedule_id=${scheduleId}`);
        const data = await res.json();
        const tbody = document.getElementById("db-seats-body");
        tbody.innerHTML = "";
        
        data.forEach(s => {
            const tr = document.createElement("tr");
            tr.innerHTML = `
                <td>${s.id}</td>
                <td>${s.seat_number}</td>
                <td><span class="status-pill ${s.status.toLowerCase()}">${s.status}</span></td>
                <td style="font-family: monospace;">${s.booking_id ? s.booking_id.substring(0, 8) + '...' : '-'}</td>
            `;
            tbody.appendChild(tr);
        });
    } catch(err) { console.error(err); }
}

async function loadNotificationsTable() {
    try {
        const res = await fetch("/notifications");
        const data = await res.json();
        const tbody = document.getElementById("db-notifications-body");
        tbody.innerHTML = "";
        
        if (data.length === 0) {
            tbody.innerHTML = `<tr><td colspan="5" class="no-data">No notifications in DB</td></tr>`;
            return;
        }

        data.reverse().forEach(n => {
            const tr = document.createElement("tr");
            
            const actionTd = document.createElement("td");
            const viewBtn = document.createElement("button");
            viewBtn.className = "btn btn-sm btn-outline";
            viewBtn.innerText = "View XML";
            viewBtn.addEventListener("click", () => showXmlModal(n.message_xml));
            actionTd.appendChild(viewBtn);

            tr.innerHTML = `
                <td style="font-family: monospace;">${n.id.substring(0, 8)}...</td>
                <td style="font-family: monospace;">${n.booking_id.substring(0, 8)}...</td>
                <td>${n.recipient_email}</td>
                <td><span class="status-pill ${n.status.toLowerCase()}">${n.status}</span></td>
            `;
            tr.appendChild(actionTd);
            tbody.appendChild(tr);
        });
    } catch(err) { console.error(err); }
}

// XML Modal Visualizer
function showXmlModal(xmlString) {
    const formattedXml = formatXml(xmlString);
    const display = document.getElementById("xml-display");
    
    // Simple escapes for safe HTML rendering inside pre/code
    display.textContent = formattedXml;
    
    document.getElementById("xml-modal").style.display = "block";
}

// Simple XML Indenter
function formatXml(xml) {
    let formatted = '';
    let reg = /(<[^>]+>)/g;
    let parts = xml.split(reg);
    let pad = 0;
    
    parts.forEach(part => {
        if (part.match(/^<\/\w/)) {
            pad -= 1;
        }
        
        if (part.trim() !== '') {
            formatted += '  '.repeat(Math.max(0, pad)) + part.trim() + '\n';
        }
        
        if (part.match(/^<\w[^>]*[^\/]>$/)) {
            pad += 1;
        }
    });
    
    return formatted.trim();
}
