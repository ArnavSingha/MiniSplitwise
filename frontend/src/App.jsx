import { useEffect, useState } from 'react';

const API_BASE_URL = import.meta.env.VITE_API_BASE_URL || 'http://localhost:8000';
const GROUP_ID = 1;

function App() {
  const [group, setGroup] = useState(null);
  const [balances, setBalances] = useState([]);
  const [settlements, setSettlements] = useState([]);
  const [description, setDescription] = useState('');
  const [amount, setAmount] = useState('');
  const [payerAmounts, setPayerAmounts] = useState({});
  const [participantIds, setParticipantIds] = useState([]);
  const [error, setError] = useState('');
  const [success, setSuccess] = useState('');
  const [loading, setLoading] = useState(true);
  const [submitting, setSubmitting] = useState(false);

  async function loadGroup() {
    setLoading(true);
    setError('');
    try {
      const [groupResponse, balanceResponse, settlementResponse] = await Promise.all([
        fetch(`${API_BASE_URL}/groups/${GROUP_ID}`),
        fetch(`${API_BASE_URL}/groups/${GROUP_ID}/balances`),
        fetch(`${API_BASE_URL}/groups/${GROUP_ID}/settlements`),
      ]);
      if (!groupResponse.ok || !balanceResponse.ok || !settlementResponse.ok) {
        throw new Error('Failed to load group data');
      }

      const nextGroup = await groupResponse.json();
      setGroup(nextGroup);
      setBalances(await balanceResponse.json());
      setSettlements(await settlementResponse.json());
      if (participantIds.length === 0) {
        setParticipantIds(nextGroup.members.map((member) => member.id));
      }
    } catch (err) {
      setError(err.message);
    } finally {
      setLoading(false);
    }
  }

  useEffect(() => {
    loadGroup();
  }, []);

  // Clear messages after 3 seconds
  useEffect(() => {
    if (success) {
      const timer = setTimeout(() => setSuccess(''), 3000);
      return () => clearTimeout(timer);
    }
  }, [success]);

  function updateAmount(value) {
    setAmount(value);
    if (!group?.members.length) {
      return;
    }

    const [firstMember, ...otherMembers] = group.members;
    const onlyFirstPayerIsUsed = otherMembers.every((member) => !payerAmounts[member.id]);
    if (onlyFirstPayerIsUsed) {
      setPayerAmounts({ ...payerAmounts, [firstMember.id]: value });
    }
  }

  function toggleParticipant(memberId) {
    setParticipantIds((current) =>
      current.includes(memberId)
        ? current.filter((id) => id !== memberId)
        : [...current, memberId],
    );
  }

  async function submitExpense(event) {
    event.preventDefault();
    setError('');
    setSuccess('');

    if (!description.trim()) {
      setError('Please enter a description');
      return;
    }
    if (!amount || Number(amount) <= 0) {
      setError('Please enter a valid amount');
      return;
    }

    const payers = group.members
      .map((member) => ({
        member_id: member.id,
        amount: payerAmounts[member.id],
      }))
      .filter((payer) => payer.amount && Number(payer.amount) > 0);

    if (payers.length === 0) {
      setError('Please specify at least one payer');
      return;
    }

    if (participantIds.length === 0) {
      setError('Please select at least one participant');
      return;
    }

    const totalPaid = payers.reduce((sum, p) => sum + Number(p.amount), 0);
    if (Math.abs(totalPaid - Number(amount)) > 0.01) {
      setError(`Total paid (${totalPaid}) must equal amount (${amount})`);
      return;
    }

    setSubmitting(true);
    try {
      const response = await fetch(`${API_BASE_URL}/groups/${GROUP_ID}/expenses`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          description,
          amount,
          payers,
          participant_ids: participantIds,
        }),
      });
      if (!response.ok) {
        const body = await response.json();
        throw new Error(body.detail || 'Could not add expense');
      }

      setSuccess(`✓ Added "${description}" for $${amount}`);
      setDescription('');
      setAmount('');
      setPayerAmounts({});
      setParticipantIds(group.members.map((member) => member.id));
      await loadGroup();
    } catch (err) {
      setError(err.message);
    } finally {
      setSubmitting(false);
    }
  }

  if (loading && !group) {
    return (
      <main className="app-shell loading-shell">
        <div className="loader">Loading your group...</div>
      </main>
    );
  }

  return (
    <main className="app-shell">
      <header className="app-header">
        <div>
          <p className="eyebrow">Shared expenses</p>
          <h1>Mini Splitwise</h1>
        </div>
        <div className="status-pill">
          <span className="status-dot"></span>
          Live
        </div>
      </header>

      {error && (
        <p className="alert alert-error" role="alert">
          {error}
        </p>
      )}
      {success && (
        <p className="alert alert-success" role="alert">
          {success}
        </p>
      )}

      {group && (
        <>
          <section className="group-hero">
            <div>
              <p className="eyebrow">Current group</p>
              <h2>{group.name}</h2>
            </div>
            <div className="hero-stat">
              <span>{group.members.length}</span>
              members
            </div>
            <div className="hero-stat">
              <span>{group.expenses.length}</span>
              expenses
            </div>
          </section>

          <section className="panel">
            <h3>Members ({group.members.length})</h3>
            <ul className="member-list">
              {group.members.map((member) => (
                <li key={member.id} title={`ID: ${member.id}`}>
                  {member.name}
                </li>
              ))}
            </ul>
          </section>

          <section className="panel form-panel">
            <h3>Add New Expense</h3>
            <form onSubmit={submitExpense}>
              <p className="field">
                <label htmlFor="description">
                  Description
                  <input
                    id="description"
                    value={description}
                    onChange={(event) => setDescription(event.target.value)}
                    placeholder="e.g., Gas, Dinner, Hotel"
                    disabled={submitting}
                  />
                </label>
              </p>
              <p className="field">
                <label htmlFor="amount">
                  Amount
                  <input
                    id="amount"
                    type="number"
                    min="0.01"
                    step="0.01"
                    value={amount}
                    onChange={(event) => updateAmount(event.target.value)}
                    placeholder="0.00"
                    disabled={submitting}
                  />
                </label>
              </p>

              <fieldset disabled={submitting}>
                <legend>Who Paid?</legend>
                {group.members.map((member) => (
                  <label key={member.id} className="payer-label">
                    <span className="member-name">{member.name}</span>
                    <input
                      type="number"
                      min="0"
                      step="0.01"
                      value={payerAmounts[member.id] || ''}
                      onChange={(event) =>
                        setPayerAmounts({ ...payerAmounts, [member.id]: event.target.value })
                      }
                      placeholder="$0"
                    />
                  </label>
                ))}
              </fieldset>

              <fieldset disabled={submitting}>
                <legend>Split Among</legend>
                {group.members.map((member) => (
                  <label key={member.id} className="checkbox-label">
                    <input
                      type="checkbox"
                      checked={participantIds.includes(member.id)}
                      onChange={() => toggleParticipant(member.id)}
                    />
                    {member.name}
                  </label>
                ))}
              </fieldset>

              <button type="submit" disabled={submitting}>
                {submitting ? '⏳ Adding...' : '➕ Add Expense'}
              </button>
            </form>
          </section>

          <section className="panel">
            <h3>Recent Expenses ({group.expenses.length})</h3>
            {group.expenses.length === 0 ? (
              <p className="empty-state">No expenses yet. Add one to get started!</p>
            ) : (
              <ul className="expense-list">
                {group.expenses.slice().reverse().map((expense) => (
                  <li key={expense.id}>
                    <div className="expense-info">
                      <span className="expense-desc">{expense.description}</span>
                    </div>
                    <strong className="expense-amount">${parseFloat(expense.amount).toFixed(2)}</strong>
                  </li>
                ))}
              </ul>
            )}
          </section>

          <section className="panel">
            <h3>Current Balances</h3>
            {balances.length === 0 ? (
              <p className="empty-state">Everyone is settled up!</p>
            ) : (
              <ul className="balance-list">
                {balances.map((balance) => {
                  const amount = parseFloat(balance.amount);
                  const status = amount > 0 ? 'positive' : amount < 0 ? 'negative' : 'neutral';
                  return (
                    <li className={status} key={balance.member_id}>
                      <span className="balance-name">{balance.member_name}</span>
                      <strong className="balance-amount">
                        {amount > 0 ? '+' : ''} ${amount.toFixed(2)}
                      </strong>
                    </li>
                  );
                })}
              </ul>
            )}
          </section>

          <section className="panel">
            <h3>Settlement Plan</h3>
            {settlements.length === 0 ? (
              <p className="empty-state">✓ Everyone is settled. Great job!</p>
            ) : (
              <ul className="settlement-list">
                {settlements.map((settlement, idx) => (
                  <li key={idx}>
                    <span className="settlement-from">{settlement.from_member_name}</span>
                    <span className="settlement-arrow">→</span>
                    <span className="settlement-to">{settlement.to_member_name}</span>
                    <strong className="settlement-amount">${parseFloat(settlement.amount).toFixed(2)}</strong>
                  </li>
                ))}
              </ul>
            )}
          </section>
        </>
      )}
    </main>
  );
}

export default App;
    } catch (err) {
      setError(err.message);
    }
  }

  if (loading && !group) {
    return <main className="app-shell loading-shell">Loading...</main>;
  }

  return (
    <main className="app-shell">
      <header className="app-header">
        <div>
          <p className="eyebrow">Shared expenses</p>
          <h1>Mini Splitwise</h1>
        </div>
        <div className="status-pill">Live</div>
      </header>

      {error && <p className="alert" role="alert">{error}</p>}

      {group && (
        <>
          <section className="group-hero">
            <div>
              <p className="eyebrow">Current group</p>
              <h2>{group.name}</h2>
            </div>
            <div className="hero-stat">
              <span>{group.members.length}</span>
              members
            </div>
            <div className="hero-stat">
              <span>{group.expenses.length}</span>
              expenses
            </div>
          </section>

          <section className="panel">
            <h3>Members</h3>
            <ul className="member-list">
              {group.members.map((member) => (
                <li key={member.id}>{member.name}</li>
              ))}
            </ul>
          </section>

          <section className="panel form-panel">
            <h3>Add expense</h3>
            <form onSubmit={submitExpense}>
              <p className="field">
                <label>
                  Description
                  <input
                    value={description}
                    onChange={(event) => setDescription(event.target.value)}
                    required
                  />
                </label>
              </p>
              <p className="field">
                <label>
                  Amount
                  <input
                    type="number"
                    min="0.01"
                    step="0.01"
                    value={amount}
                    onChange={(event) => updateAmount(event.target.value)}
                    required
                  />
                </label>
              </p>

              <fieldset>
                <legend>Payers</legend>
                {group.members.map((member) => (
                  <label key={member.id}>
                    {member.name}
                    <input
                      type="number"
                      min="0"
                      step="0.01"
                      value={payerAmounts[member.id] || ''}
                      onChange={(event) =>
                        setPayerAmounts({ ...payerAmounts, [member.id]: event.target.value })
                      }
                    />
                  </label>
                ))}
              </fieldset>

              <fieldset>
                <legend>Split among</legend>
                {group.members.map((member) => (
                  <label key={member.id}>
                    <input
                      type="checkbox"
                      checked={participantIds.includes(member.id)}
                      onChange={() => toggleParticipant(member.id)}
                    />
                    {member.name}
                  </label>
                ))}
              </fieldset>

              <button type="submit">Add expense</button>
            </form>
          </section>

          <section className="panel">
            <h3>Expenses</h3>
            {group.expenses.length === 0 ? (
              <p className="empty-state">No expenses yet.</p>
            ) : (
              <ul className="expense-list">
                {group.expenses.map((expense) => (
                  <li key={expense.id}>
                    <span>{expense.description}</span>
                    <strong>${expense.amount}</strong>
                  </li>
                ))}
              </ul>
            )}
          </section>

          <section className="panel">
            <h3>Balances</h3>
            <ul className="balance-list">
              {balances.map((balance) => (
                <li
                  className={
                    Number(balance.amount) > 0
                      ? 'positive'
                      : Number(balance.amount) < 0
                        ? 'negative'
                        : ''
                  }
                  key={balance.member_id}
                >
                  <span>{balance.member_name}</span>
                  <strong>${balance.amount}</strong>
                </li>
              ))}
            </ul>
          </section>

          <section className="panel">
            <h3>Settlement plan</h3>
            {settlements.length === 0 ? (
              <p className="empty-state">Everyone is settled.</p>
            ) : (
              <ul className="settlement-list">
                {settlements.map((settlement) => (
                  <li
                    key={`${settlement.from_member_id}-${settlement.to_member_id}-${settlement.amount}`}
                  >
                    {settlement.from_member_name} pays {settlement.to_member_name} $
                    {settlement.amount}
                  </li>
                ))}
              </ul>
            )}
          </section>
        </>
      )}
    </main>
  );
}

export default App;
