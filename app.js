let sampleUniverses = [];

async function initDashboard() {
  try {
    const [summaryDataResponse, sampleUniversesResponse] = await Promise.all([
      fetch("summary_data.json"),
      fetch("sample_universes.json")
    ]);

    const summaryData = await summaryDataResponse.json();
    sampleUniverses = await sampleUniversesResponse.json();

    renderMetaData(summaryData.meta);
    renderOddsChart(summaryData.teams);
    drawRandomUniverse();
  } catch (error) {
    document.getElementById("meta-info").textContent =
      "Error loading data. Make sure you open this page using VS Code Live Server.";
    console.error("Error loading data:", error);
  }
}

function renderMetaData(meta) {
  const completed = meta.completed_games || 180;
  const sims = meta.num_simulations || 1000;
  document.getElementById("meta-info").textContent =
    `Verified Pipeline • Last Run: ${meta.last_updated} • ${completed} Games Played • ${sims.toLocaleString()} Simulations`;
}

function renderOddsChart(teams) {
  const topTeams = teams.slice(0, 16).reverse();

  const trace = {
    type: "bar",
    orientation: "h",
    x: topTeams.map(t => t.playoff_prob),
    y: topTeams.map(t => `${t.team} (${t.current_wins}-${t.current_losses})`),
    text: topTeams.map(t => `${t.playoff_prob}%`),
    textposition: "outside",
    marker: {
      color: topTeams.map(t => {
        if (t.playoff_prob >= 95) return "#15803d"; // Green for near-locks
        if (t.playoff_prob >= 50) return "#0f53ba"; // Navy for favorites
        return "#7aa6eb";                           // Light blue for bubble teams
      })
    },
    hovertemplate:
      "<b>%{y}</b><br>" +
      "Make Playoffs: <b>%{x}%</b><br>" +
      "Win Division: %{customdata[0]}%<br>" +
      "#1 Seed Odds: %{customdata[1]}%<br>" +
      "Current Elo: %{customdata[2]} (Proj: %{customdata[3]} wins)<extra></extra>",
    customdata: topTeams.map(t => [
      t.div_prob,
      t.first_seed_prob,
      t.current_elo,
      t.projected_wins
    ])
  };

  const layout = {
    margin: { l: 95, r: 45, t: 10, b: 40 },
    xaxis: {
      title: "Playoff Probability (%)",
      range: [0, 114],
      gridcolor: "#eee"
    },
    yaxis: { automargin: true },
    paper_bgcolor: "rgba(0,0,0,0)",
    plot_bgcolor: "rgba(0,0,0,0)",
    font: { family: "-apple-system, BlinkMacSystemFont, Segoe UI, sans-serif", size: 12 }
  };

  Plotly.newPlot("odds-chart", [trace], layout, { responsive: true, displayModeBar: false });
}

function renderConferenceTable(tbodyId, seeds) {
  const tbody = document.getElementById(tbodyId);
  tbody.innerHTML = "";
  seeds.forEach(row => {
    const losses = 17 - row.wins;
    const isDivWinner = row.seed <= 4;
    const tr = document.createElement("tr");
    tr.innerHTML = `
      <td><strong>#${row.seed}</strong></td>
      <td><strong>${row.team}</strong>${isDivWinner ? "" : " <span style='color:#666;font-size:0.75rem;'>WC</span>"}</td>
      <td>${row.wins}-${losses}</td>
      <td>${row.final_elo}</td>
    `;
    tbody.appendChild(tr);
  });
}

function drawRandomUniverse() {
  if (!sampleUniverses.length) return;

  const randomIndex = Math.floor(Math.random() * sampleUniverses.length);
  const universe = sampleUniverses[randomIndex];

  document.getElementById("universe-id").textContent = `Universe #${universe.universe_id}`;

  const afcTop = universe.afc_seeds[0];
  const nfcTop = universe.nfc_seeds[0];

  document.getElementById("universe-headline").textContent =
    `AFC #1 Seed: ${afcTop.team} (${afcTop.wins}-${17 - afcTop.wins}) • NFC #1 Seed: ${nfcTop.team} (${nfcTop.wins}-${17 - nfcTop.wins})`;

  renderConferenceTable("afc-body", universe.afc_seeds);
  renderConferenceTable("nfc-body", universe.nfc_seeds);

  const upsets = universe.games
    .map(g => {
      const winnerProb = g.winner === g.home ? g.home_prob : +(100 - g.home_prob).toFixed(1);
      return { ...g, winnerProb };
    })
    .filter(g => g.winnerProb < 40)
    .sort((a, b) => a.winnerProb - b.winnerProb)
    .slice(0, 5);

  const upsetsList = document.getElementById("upsets-list");
  upsetsList.innerHTML = "";

  if (upsets.length === 0) {
    upsetsList.innerHTML = "<li>No major upsets (&lt;40% win probability) occurred in this timeline.</li>";
  } else {
    upsets.forEach(u => {
      const loser = u.winner === u.home ? u.away : u.home;
      const li = document.createElement("li");
      li.innerHTML = `<strong>Wk ${u.week}:</strong> <span class="upset-tag">${u.winner}</span> over ${loser} (<strong>${u.winnerProb}%</strong> odds)`;
      upsetsList.appendChild(li);
    });
  }
}

document.getElementById("draw-btn").addEventListener("click", drawRandomUniverse);
initDashboard();
