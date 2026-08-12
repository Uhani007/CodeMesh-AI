'use client';

import { useEffect, useState } from 'react';
import { apiFetch } from '../../../../lib/api';

type Member = { id: number; user_id: number; role: string };

const ASSIGNABLE_ROLES = ['ADMIN', 'DEVELOPER', 'VIEWER'];

export default function OrganizationMembersPage({ params }: { params: { id: string } }) {
  const orgId = params.id;
  const [members, setMembers] = useState<Member[]>([]);
  const [email, setEmail] = useState('');
  const [role, setRole] = useState('VIEWER');
  const [error, setError] = useState('');
  const [loading, setLoading] = useState(true);

  async function load() {
    setLoading(true);
    setError('');
    try {
      setMembers(await apiFetch(`/organizations/${orgId}/members`));
    } catch (e: any) {
      setError(e.message || 'Failed to load members');
    } finally {
      setLoading(false);
    }
  }

  useEffect(() => {
    load();
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [orgId]);

  async function invite(e: React.FormEvent) {
    e.preventDefault();
    setError('');
    try {
      await apiFetch(`/organizations/${orgId}/members`, {
        method: 'POST',
        body: JSON.stringify({ email, role }),
      });
      setEmail('');
      await load();
    } catch (e: any) {
      setError(e.message || 'Failed to add member');
    }
  }

  async function changeRole(memberId: number, newRole: string) {
    setError('');
    try {
      await apiFetch(`/organizations/${orgId}/members/${memberId}`, {
        method: 'PATCH',
        body: JSON.stringify({ role: newRole }),
      });
      await load();
    } catch (e: any) {
      setError(e.message || 'Failed to update role');
    }
  }

  async function remove(memberId: number) {
    setError('');
    try {
      await apiFetch(`/organizations/${orgId}/members/${memberId}`, { method: 'DELETE' });
      await load();
    } catch (e: any) {
      setError(e.message || 'Failed to remove member');
    }
  }

  return (
    <main style={{ maxWidth: 640, margin: '2rem auto', fontFamily: 'system-ui' }}>
      <h1>Organization {orgId} · Members</h1>
      <p style={{ color: '#666' }}>Roles: OWNER, ADMIN, DEVELOPER, VIEWER</p>

      {error && <p style={{ color: 'crimson' }}>{error}</p>}

      <form onSubmit={invite} style={{ display: 'flex', gap: 8, margin: '1rem 0' }}>
        <input
          type="email"
          placeholder="user@example.com"
          value={email}
          onChange={(e) => setEmail(e.target.value)}
          required
        />
        <select value={role} onChange={(e) => setRole(e.target.value)}>
          {ASSIGNABLE_ROLES.map((r) => (
            <option key={r} value={r}>{r}</option>
          ))}
        </select>
        <button type="submit">Add member</button>
      </form>

      {loading ? (
        <p>Loading…</p>
      ) : (
        <table style={{ width: '100%', borderCollapse: 'collapse' }}>
          <thead>
            <tr>
              <th style={{ textAlign: 'left' }}>User ID</th>
              <th style={{ textAlign: 'left' }}>Role</th>
              <th />
            </tr>
          </thead>
          <tbody>
            {members.map((m) => (
              <tr key={m.id} style={{ borderTop: '1px solid #eee' }}>
                <td>{m.user_id}</td>
                <td>
                  {m.role === 'OWNER' ? (
                    <strong>OWNER</strong>
                  ) : (
                    <select value={m.role} onChange={(e) => changeRole(m.id, e.target.value)}>
                      {ASSIGNABLE_ROLES.map((r) => (
                        <option key={r} value={r}>{r}</option>
                      ))}
                    </select>
                  )}
                </td>
                <td style={{ textAlign: 'right' }}>
                  {m.role !== 'OWNER' && (
                    <button onClick={() => remove(m.id)}>Remove</button>
                  )}
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      )}
    </main>
  );
}
