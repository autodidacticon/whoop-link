env "local" {
  url = "postgres://wp_user:wp_password@postgres:5432/wellness_pledge?sslmode=disable"
  dev = "postgres://wp_user:wp_password@postgres:5432/wellness_pledge_dev?sslmode=disable"
  migration {
    dir             = "file://migrations"
    revisions_schema = "atlas_schema_revisions"
  }
}
