import { Link } from 'react-router-dom';

export default function Navbar() {
  return (
    <nav className="navbar">
      <Link to="/" className="navbar-brand">
        virtual<span>scribe</span>
      </Link>
    </nav>
  );
}
