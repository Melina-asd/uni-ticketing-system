import { useEffect, useState } from 'react';

export function useRequest(load, key = '') {
  const [result, setResult] = useState(null);
  useEffect(() => {
    let active = true;
    load(key).then(
      (data) => { if (active) setResult({ load, key, data }); },
      (error) => { if (active) setResult({ load, key, error }); },
    );
    return () => { active = false; };
  }, [load, key]);
  return result?.load === load && result.key === key ? result : { loading: true };
}
