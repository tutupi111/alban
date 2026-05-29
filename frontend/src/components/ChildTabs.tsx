import { ChildProfile } from '../api/client';
import { childTabIcon } from '../utils/timeline';

interface Props {
  children: ChildProfile[];
  selectedId: string | null;
  onSelect: (id: string | null) => void;
  showAll?: boolean;
}

export default function ChildTabs({ children, selectedId, onSelect, showAll = true }: Props) {
  return (
    <div className="flex gap-2 overflow-x-auto pb-1 -mx-1 px-1 scrollbar-hide">
      {showAll && (
        <button
          type="button"
          onClick={() => onSelect(null)}
          className={`shrink-0 flex items-center gap-1.5 px-4 py-2.5 rounded-full text-sm font-medium transition ${
            selectedId === null
              ? 'bg-primary-600 text-white shadow-sm'
              : 'bg-white text-stone-600 border border-stone-200'
          }`}
        >
          <span>🏠</span>
          全部
        </button>
      )}
      {children.map(child => (
        <button
          key={child.id}
          type="button"
          onClick={() => onSelect(child.id)}
          className={`shrink-0 flex items-center gap-1.5 px-4 py-2.5 rounded-full text-sm font-medium transition ${
            selectedId === child.id
              ? 'bg-primary-600 text-white shadow-sm'
              : 'bg-white text-stone-600 border border-stone-200'
          }`}
        >
          <span>{childTabIcon(child.name)}</span>
          {child.name}
        </button>
      ))}
    </div>
  );
}
