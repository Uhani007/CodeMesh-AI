export default function RepositoryPage({ params }: { params: { id: string } }) {
  return <main><h1>Repository {params.id}</h1></main>;
}
