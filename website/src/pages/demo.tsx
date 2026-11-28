import React, {useEffect} from 'react';
import useBaseUrl from '@docusaurus/useBaseUrl';
import Layout from '@theme/Layout';

export default function Demo(): JSX.Element {
  const target = useBaseUrl('/app/');

  useEffect(() => {
    window.location.replace(target);
  }, [target]);

  return (
    <Layout title="Live demo" description="Try the real dbt-Workbench UI with the bundled sample dbt project.">
      <main style={{padding: '3rem 2rem', textAlign: 'center'}}>
        <p>Opening the live demo… <a href={target}>Open it now</a>.</p>
      </main>
    </Layout>
  );
}
