# Delete only staged build copies, never the working tree. Neither stage
# may consume leftover working-tree JSON or committed Rust intermediates.
{ fixtureNames }:
''
  for fixture in ${fixtureNames}; do
    rm -f "../$fixture.json"
  done
  rm -f ../generated/*.rs
''
