import { useEffect, useRef, useState } from "react";


export function usePreviewUrl() {
  const [previewUrl, setPreviewUrl] = useState<string | null>(null);
  const latestUrl = useRef<string | null>(null);

  useEffect(() => {
    return () => {
      revokeBlobUrl(latestUrl.current);
    };
  }, []);

  function setPreview(nextUrl: string) {
    setPreviewUrl((current) => {
      revokeBlobUrl(current);
      latestUrl.current = nextUrl;
      return nextUrl;
    });
  }

  return { previewUrl, setPreview };
}


function revokeBlobUrl(url: string | null) {
  if (url?.startsWith("blob:")) {
    URL.revokeObjectURL(url);
  }
}
