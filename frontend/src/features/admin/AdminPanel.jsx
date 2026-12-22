import { useState } from "react";
import Modal from "../../components/Modal.jsx";
import Segmented from "../../components/Segmented.jsx";
import AdminProducts from "./AdminProducts.jsx";
import AdminUsers from "./AdminUsers.jsx";

const SECTIONS = [
  { key: "users", label: "Użytkownicy" },
  { key: "products", label: "Baza produktów" },
];

/** Panel administratora: użytkownicy (role, hasła, dodawanie, usuwanie) i baza produktów. */
export default function AdminPanel({ me, onClose }) {
  const [section, setSection] = useState("users");
  return (
    <Modal title="⚙️ Ustawienia" onClose={onClose} closeButton className="admin-panel">
      <Segmented options={SECTIONS} value={section} onChange={setSection} className="admin-sections" />
      {section === "users" ? <AdminUsers me={me} /> : <AdminProducts />}
    </Modal>
  );
}
