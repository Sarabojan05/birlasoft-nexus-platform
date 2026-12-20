shell('incidents','AI Incident Analyzer','<div class="grid grid-2"><form class="card" id="incidentForm"><div class="card-head"><div class="card-title">Incident details</div></div><div class="form-grid"><div class="field full"><label>Incident title</label><input name="title" required minlength="3" value="Application response delay"></div><div class="field"><label>Customer</label><select name="customerName"><option>Northstar Banking</option><option>Harbor Health Network</option><option>BrightMart Retail</option></select></div><div class="field"><label>Application or service</label><input name="application" required minlength="2" value="Secure Banking Portal"></div><div class="field full"><label>Description</label><textarea name="description" required minlength="10">Customers are experiencing intermittent delays while loading account balances.</textarea></div><div class="field"><label>Impact</label><select name="impact"><option>High</option><option>Medium</option><option>Low</option></select></div><div class="field"><label>Urgency</label><select name="urgency"><option>High</option><option>Medium</option><option>Low</option></select></div><div class="field full"><label>Priority</label><select name="priority"><option>P1</option><option>P2</option><option>P3</option><option>P4</option></select></div><div class="full"><button class="btn btn-primary" id="analyze">Analyze incident</button></div></div></form><div id="result" class="card analysis"><div class="card-head"><div class="card-title">AI analysis</div></div><p class="muted">Submit an incident to generate a structured analysis.</p></div></div>');
document.getElementById('incidentForm').addEventListener('submit', async e => {
  e.preventDefault();
  const form = new FormData(e.target);
  const payload = Object.fromEntries(form);
  const btn = document.getElementById('analyze');
  const result = document.getElementById('result');
  btn.disabled = true;
  btn.innerHTML = '<span class="loader"></span>';
  result.innerHTML = '<div class="loader"></div>';

  try {
    const created = await api('/incidents', {
      method: 'POST',
      headers: {'Content-Type': 'application/json'},
      body: JSON.stringify(payload)
    });
    const d = await api('/incidents/analyze', {
      method: 'POST',
      headers: {'Content-Type': 'application/json'},
      body: JSON.stringify(payload)
    });
    const a = d.analysis;
    const source = d.source === 'gemini'
      ? '<span class="status status-good">GEMINI RESPONSE</span>'
      : '<span class="status status-warning">DEMO FALLBACK · NO GEMINI RESPONSE</span>';

    result.innerHTML = `<div class="card-head"><div class="card-title">Analysis and submission result</div>${source}</div>
      <p><span class="status status-good">CREATED · ${created.incident.id}</span></p>
      <p><strong>Category</strong><br>${a.category || 'Not available'}</p>
      <p><strong>Suggested severity</strong><br>${a.severity || payload.priority}</p>
      <p><strong>Possible root cause</strong><br>${a.rootCause || 'Not available'}</p>
      <p><strong>Technical explanation</strong><br>${a.technicalExplanation || a.rawResponse || 'Not available'}</p>
      <p><strong>Troubleshooting steps</strong></p>
      <ol>${(a.troubleshootingSteps || []).map(s => `<li>${s}</li>`).join('')}</ol>
      <p><strong>Customer-friendly explanation</strong><br>${a.customerExplanation || 'Not available'}</p>
      <p><strong>Suggested next action</strong><br>${a.nextAction || 'Not available'}</p>`;
  } catch (error) {
    result.innerHTML = `<div class="error">${error.message}</div>`;
  } finally {
    btn.disabled = false;
    btn.textContent = 'Analyze incident';
  }
});
