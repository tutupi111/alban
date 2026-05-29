import { useEffect, useState } from 'react';
import { fetchAuthenticatedBlob } from '../api/client';

interface Props {
  src: string;
  alt?: string;
  className?: string;
}

export default function AuthImage({ src, alt = '', className = '' }: Props) {
  const [blobUrl, setBlobUrl] = useState('');

  useEffect(() => {
    let revoked = false;
    let objectUrl = '';

    fetchAuthenticatedBlob(src)
      .then(blob => {
        if (!revoked) {
          objectUrl = URL.createObjectURL(blob);
          setBlobUrl(objectUrl);
        }
      })
      .catch(() => {});

    return () => {
      revoked = true;
      if (objectUrl) URL.revokeObjectURL(objectUrl);
    };
  }, [src]);

  if (!blobUrl) {
    return <div className={`bg-stone-200 animate-pulse ${className}`} />;
  }

  return <img src={blobUrl} alt={alt} className={className} loading="lazy" />;
}
