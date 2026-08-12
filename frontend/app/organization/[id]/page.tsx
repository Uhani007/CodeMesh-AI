export default function OrganizationPage({ params }: { params: { id: string } }) {
  return <main><h1>Organization {params.id}</h1></main>;
}
