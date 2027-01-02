from OrganismEngine.OrganismEngine import OrganismEngine
from BioModel.MetabolismEngine import MetabolismEngine


organism_engine = OrganismEngine(initial_energy=100.0)

metabolism_engine = MetabolismEngine(
    organism_engine=organism_engine
)

organism = organism_engine.create_organism()

report = metabolism_engine.calculate_metabolism(
    organism,
    "deep_sea"
)


print("\n========== METABOLISM REPORT ==========")

print(f"Environment: {report.environment}")

print("\n--- Environmental Energy ---")
print(f"Environmental energy: {report.environmental_energy:.4f}")

print("\n--- Actual Organism Costs ---")
print(f"Genome cost: {report.genome_cost}")
print(f"Translation cost: {report.translation_cost}")
print(f"Maintenance cost: {report.maintenance_cost}")

print("\n--- Reference Organism Costs ---")
print(f"Reference environmental energy: {report.reference_environmental_energy:.4f}")
print(f"Reference genome cost: {report.reference_genome_cost}")
print(f"Reference translation cost: {report.reference_translation_cost}")
print(f"Reference maintenance cost: {report.reference_maintenance_cost}")

print("\n--- Normalized Organism Costs ---")
print(f"Normalized genome cost: {report.normalized_genome_cost:.4f}")
print(f"Normalized translation cost: {report.normalized_translation_cost:.4f}")
print(f"Normalized maintenance cost: {report.normalized_maintenance_cost:.4f}")

print("\n--- Final Energy Balance ---")
print(f"Net energy change: {report.net_energy_change:.4f}")

print("\n--- Replication Costs ---")
print(f"Raw replication cost: {report.replication_cost:.4f}")
print(f"Normalized replication cost: {report.normalized_replication_cost:.4f}")
