import { useEffect, useState } from 'react';
import { fetchAuthenticatedBlob, resolveApiUrl } from '../api/client';

interface Props {
  src: string;
  className?: string;
}

export default function AuthVideo({ src, className = '' }: Props) {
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
    return <div className={`bg-stone-800 animate-pulse ${className}`} />;
  }

  return <video src={blobUrl} controls className={className} playsInline />;
}
