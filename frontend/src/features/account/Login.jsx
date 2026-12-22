import { useState } from "react";
import { api } from "../../api/client.js";
import { useApiMutation } from "../../api/queries.js";
import { ME_KEY, queryClient } from "../../api/queryClient.js";
import ErrorMessage from "../../components/ErrorMessage.jsx";

export default function Login() {
  const [username, setUsername] = useState("");
  const [password, setPassword] = useState("");
  const login = useApiMutation((body) => api.post("/auth/login", body), {
    inlineError: true,
    onSuccess: (user) => queryClient.setQueryData(ME_KEY, user),
  });

  function submit(e) {
    e.preventDefault();
    login.mutate({ username: username.trim(), password });
  }

  return (
    <div className="login-page">
      <form className="card login-card" onSubmit={submit}>
        <img src="/frog.svg" alt="" className="login-logo" />
        <h1>Frog Home</h1>
        <label className="field">
          <span>Login</span>
          <input
            className="input"
            value={username}
            onChange={(e) => setUsername(e.target.value)}
            autoComplete="username"
            autoCapitalize="none"
            autoFocus
          />
        </label>
        <label className="field">
          <span>Hasło</span>
          <input
            className="input"
            type="password"
            value={password}
            onChange={(e) => setPassword(e.target.value)}
            autoComplete="current-password"
          />
        </label>
        <ErrorMessage error={login.error} />
        <button className="btn primary" disabled={login.isPending || !username.trim() || !password}>
          Zaloguj
        </button>
      </form>
    </div>
  );
}
