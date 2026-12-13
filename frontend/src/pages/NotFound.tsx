import { Link } from 'react-router-dom';
import { buttonClass } from '@/components/ui/button';

export default function NotFound() {
  return (
    <div className="py-24 text-center">
      <p className="font-mono text-3xl">404</p>
      <h1 className="mt-4">Page not found</h1>
      <Link to="/" className={buttonClass('primary', 'mt-6')}>
        Back to the scanner
      </Link>
    </div>
  );
}
