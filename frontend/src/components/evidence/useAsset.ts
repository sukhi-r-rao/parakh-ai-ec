import { useQuery } from "@tanstack/react-query";
import { useEffect, useState } from "react";
import { getAsset } from "../../api/client";

/**
 * Assets need the access token in a header, so an <img> or <audio> tag cannot
 * load them directly. Fetch the bytes and hand out a local object URL.
 */
export function useAsset(url: string | null | undefined, token: string): string | null {
  const { data } = useQuery({
    queryKey: ["asset", url],
    queryFn: () => getAsset(url!, token),
    enabled: Boolean(url),
    staleTime: Infinity,
  });
  const [objectUrl, setObjectUrl] = useState<string | null>(null);

  useEffect(() => {
    if (!data) return;
    const created = URL.createObjectURL(data);
    // The object URL is an external resource that must be revoked, so it lives in an effect.
    // eslint-disable-next-line react-hooks/set-state-in-effect
    setObjectUrl(created);
    return () => URL.revokeObjectURL(created);
  }, [data]);

  return objectUrl;
}
