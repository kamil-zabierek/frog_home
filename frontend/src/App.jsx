import { useMe } from "./api/queries.js";
import Login from "./features/account/Login.jsx";
import Home from "./Home.jsx";

export default function App() {
  const { data: user, isPending } = useMe();
  if (isPending) return null; // sprawdzam sesję
  return user ? <Home user={user} /> : <Login />;
}
