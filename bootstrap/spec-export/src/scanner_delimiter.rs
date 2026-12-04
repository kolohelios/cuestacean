//! Explicit delimiter scanner construction profile; never used by ordinary export.
use super::*;

impl<'a> Evaluator<'a> {
    fn empty_else(&self, id: Id) -> Option<(Id, Id, Id)> {
        let Expr::Or(mark, open) = self.doc.nodes[id] else {
            return None;
        };
        let Expr::Marked(empty) = self.doc.nodes[mark] else {
            return None;
        };
        match (&self.doc.nodes[empty], &self.doc.nodes[open]) {
            (Expr::List(a, None), Expr::List(b, Some(tail)))
                if a.is_empty()
                    && b.is_empty()
                    && matches!(self.doc.nodes[*tail], Expr::Ref(_)) =>
            {
                Some((mark, empty, open))
            }
            _ => None,
        }
    }

    pub(super) fn admit_scanner_probe(&mut self) -> Result<(), Error> {
        let [root] = self.doc.roots.as_slice() else {
            return Err(Error::Unsupported("one scanner root required"));
        };
        let Expr::And(schema, body) = self.doc.nodes[*root] else {
            return Err(Error::Unsupported("scanner root requires a schema meet"));
        };
        if !matches!(&self.doc.nodes[schema], Expr::Ref(name) if name == "#ScanProgram") {
            return Err(Error::Unsupported("scanner root requires #ScanProgram"));
        }
        let mut pending = vec![body];
        while let Some(id) = pending.pop() {
            self.step(1)?;
            match &self.doc.nodes[id] {
                Expr::Struct(fields) => {
                    let mut names = BTreeSet::new();
                    for (name, child) in fields {
                        self.step(1)?;
                        if !names.insert(name) {
                            return Err(Error::Unsupported("duplicate scanner program field"));
                        }
                        pending.push(*child);
                    }
                }
                Expr::List(items, None) => pending.extend(items),
                Expr::Literal(value) => {
                    Self::literal_type(value)?;
                }
                _ => return Err(Error::Unsupported("literal scanner program required")),
            }
        }
        if self.doc.lets != 0 {
            return Err(Error::Unsupported("scanner schema declarations"));
        }
        // Every definition is checked, not just branches reached by this input.
        // References in fields/lists cross a data boundary and are not unfolded.
        // Only shallow union heads follow references without consuming data.
        for (name, &id) in &self.doc.definitions {
            self.step(1)?;
            if matches!(self.doc.nodes[id], Expr::Struct(_)) {
                let mut tags = BTreeSet::new();
                self.schema_record(id, (name != "#ScanProgram").then_some(&mut tags))?;
            } else if name != "#ScanProgram" {
                self.schema_alternatives(id, &mut BTreeSet::new(), &mut BTreeSet::new())?;
            } else {
                return Err(Error::Unsupported("scanner root schema must be a record"));
            }
        }
        self.delimiter_program(body)
    }

    fn program_field(&mut self, id: Id, name: &str) -> Result<Option<Id>, Error> {
        self.step(1)?;
        let Expr::Struct(fields) = &self.doc.nodes[id] else {
            return Err(Error::Conflict);
        };
        self.step(fields.len())?;
        Ok(fields
            .iter()
            .find(|(key, _)| key == name)
            .map(|(_, id)| *id))
    }

    fn program_tag(&mut self, id: Id) -> Result<&'a str, Error> {
        let tag = self.program_field(id, "op")?.ok_or(Error::Incomplete)?;
        match &self.doc.nodes[tag] {
            Expr::Literal(Value::String(tag)) => Ok(tag),
            _ => Err(Error::Conflict),
        }
    }

    fn delimiter_program(&mut self, id: Id) -> Result<(), Error> {
        let body = self.program_field(id, "body")?.ok_or(Error::Incomplete)?;
        let Expr::List(items, None) = &self.doc.nodes[body] else {
            return Err(Error::Conflict);
        };
        let [stmt] = *items.as_slice() else {
            return Err(Error::Unsupported(
                "one delimiter scanner statement required",
            ));
        };
        let condition = self.program_field(stmt, "condition")?;
        if self.program_tag(stmt)? != "if" {
            return Err(Error::Unsupported("delimiter scanner requires if"));
        }
        if self.program_tag(condition.ok_or(Error::Incomplete)?)? != "byteIn" {
            return Err(Error::Unsupported("delimiter scanner requires byteIn"));
        }
        for name in ["then", "else"] {
            let Some(branch) = self.program_field(stmt, name)? else {
                if name == "else" {
                    continue;
                }
                return Err(Error::Incomplete);
            };
            let Expr::List(items, None) = &self.doc.nodes[branch] else {
                return Err(Error::Conflict);
            };
            for &item in items {
                if !matches!(self.program_tag(item)?, "advance" | "setFlag" | "reject") {
                    return Err(Error::Unsupported("delimiter scanner leaf operation"));
                }
            }
        }
        Ok(())
    }

    // The raw input starts outside all closure groups, and every schema
    // term enters through the explicit #ScanProgram reference. This keeps a
    // synthesized schema tag from masquerading as an input discriminator.
    pub(super) fn scanner_candidate_tag(
        &mut self,
        terms: &[Term],
    ) -> Result<Option<&'a str>, Error> {
        let mut tag = None;
        for term in terms {
            self.step(1)?;
            if term.groups.is_empty()
                && matches!(self.doc.nodes[term.id], Expr::Struct(_))
                && let Some(field) = self.program_field(term.id, "op")?
                && let Expr::Literal(Value::String(value)) = &self.doc.nodes[field]
                && tag.replace(value.as_str()).is_some()
            {
                return Err(Error::Unsupported("multiple scanner discriminators"));
            }
        }
        Ok(tag)
    }

    pub(super) fn scanner_choose(
        &mut self,
        left: Id,
        right: Id,
        tag: &str,
    ) -> Result<Option<Id>, Error> {
        // Return the direct arm, not the terminal record reached by the proof.
        // The evaluator must still expand every Ref and assign its groups.
        let left_match = self.schema_has_tag(left, tag, 0)?;
        let right_match = self.schema_has_tag(right, tag, 0)?;
        match (left_match, right_match) {
            (true, false) => Ok(Some(left)),
            (false, true) => Ok(Some(right)),
            (false, false) => Ok(None),
            (true, true) => Err(Error::Unsupported("overlapping scanner tags")),
        }
    }

    fn schema_has_tag(&mut self, id: Id, tag: &str, depth: usize) -> Result<bool, Error> {
        self.step(1)?;
        if depth == 32 {
            return Err(Error::Limit("scanner schema selection depth"));
        }
        match &self.doc.nodes[id] {
            Expr::Ref(name) => self.schema_has_tag(self.doc.definitions[name], tag, depth + 1),
            Expr::Or(left, right) => Ok(self.schema_has_tag(*left, tag, depth + 1)?
                || self.schema_has_tag(*right, tag, depth + 1)?),
            Expr::Struct(_) => {
                let field = self
                    .program_field(id, "op")?
                    .ok_or(Error::Unsupported("missing scanner tag"))?;
                self.schema_has_tag(field, tag, depth + 1)
            }
            Expr::Literal(Value::String(value)) => Ok(value == tag),
            _ => Err(Error::Unsupported("scanner schema selection shape")),
        }
    }

    fn schema_alternatives(
        &mut self,
        id: Id,
        active: &mut BTreeSet<Id>,
        tags: &mut BTreeSet<&'a str>,
    ) -> Result<(), Error> {
        self.step(1)?;
        if active.len() == 32 {
            return Err(Error::Limit("scanner schema head depth"));
        }
        if !active.insert(id) {
            return Err(Error::Unsupported("cyclic scanner schema head"));
        }
        match &self.doc.nodes[id] {
            Expr::Ref(name) => {
                self.schema_alternatives(self.doc.definitions[name], active, tags)?
            }
            Expr::Or(a, b) => {
                self.schema_alternatives(*a, active, tags)?;
                self.schema_alternatives(*b, active, tags)?;
            }
            Expr::Struct(_) => self.schema_record(id, Some(tags))?,
            _ => {
                return Err(Error::Unsupported(
                    "scanner alternatives require tagged records",
                ));
            }
        }
        active.remove(&id);
        Ok(())
    }

    fn schema_tags(&mut self, id: Id, tags: &mut BTreeSet<&'a str>) -> Result<(), Error> {
        self.step(1)?;
        match &self.doc.nodes[id] {
            Expr::Or(a, b) => {
                self.schema_tags(*a, tags)?;
                self.schema_tags(*b, tags)
            }
            Expr::Literal(Value::String(tag)) if !tag.is_empty() => {
                if tags.insert(tag) {
                    Ok(())
                } else {
                    Err(Error::Unsupported("overlapping scanner tags"))
                }
            }
            _ => Err(Error::Unsupported("nonliteral scanner tag")),
        }
    }

    fn schema_record(
        &mut self,
        id: Id,
        mut tags: Option<&mut BTreeSet<&'a str>>,
    ) -> Result<(), Error> {
        self.step(1)?;
        let Expr::Struct(fields) = &self.doc.nodes[id] else {
            return Err(Error::Unsupported("scanner schema record"));
        };
        let mut names = BTreeSet::new();
        let mut saw_tag = false;
        for (name, field) in fields {
            let name = name.as_str();
            let field = *field;
            self.step(1)?;
            if !names.insert(name) {
                return Err(Error::Unsupported("duplicate scanner schema field"));
            }
            if name == "op"
                && let Some(tags) = tags.as_deref_mut()
            {
                self.schema_tags(field, tags)?;
                saw_tag = true;
                continue;
            }
            if name == "else"
                && tags.is_some()
                && let Some((_, _, open)) = self.empty_else(field)
            {
                self.schema_field(open)?;
                continue;
            }
            if let Expr::Optional(child) = self.doc.nodes[field] {
                self.schema_scalar(child)?;
            } else {
                self.schema_field(field)?;
            }
        }
        if tags.is_some() && !saw_tag {
            return Err(Error::Unsupported("missing scanner tag"));
        }
        Ok(())
    }

    fn schema_field(&mut self, id: Id) -> Result<(), Error> {
        self.step(1)?;
        match &self.doc.nodes[id] {
            Expr::Ref(_) => Ok(()),
            Expr::List(prefix, Some(tail)) => {
                for &item in prefix.iter().chain([tail]) {
                    if !matches!(self.doc.nodes[item], Expr::Ref(_)) {
                        self.schema_scalar(item)?;
                    } else {
                        self.step(1)?;
                    }
                }
                Ok(())
            }
            _ => self.schema_scalar(id),
        }
    }

    fn schema_scalar(&mut self, id: Id) -> Result<(), Error> {
        self.step(1)?;
        match &self.doc.nodes[id] {
            Expr::Literal(value) => {
                Self::literal_type(value)?;
                Ok(())
            }
            Expr::Type(_) => Ok(()),
            Expr::And(a, b) => match (&self.doc.nodes[*a], &self.doc.nodes[*b]) {
                (Expr::Type(Type::Uint), Expr::UpperBound(n)) if *n >= 0 => self.step(2),
                (Expr::Type(Type::String), Expr::NotEqual(Value::String(s))) if s.is_empty() => {
                    self.step(2)
                }
                (Expr::Type(Type::String), Expr::SingleScalarPattern) => self.step(2),
                _ => Err(Error::Unsupported("scanner scalar constraint")),
            },
            _ => Err(Error::Unsupported("scanner schema field constraint")),
        }
    }

    pub(super) fn scanner_else(&mut self, mut terms: Vec<Term>) -> Result<Vec<Term>, Error> {
        // A field receives both original schema and literal candidate terms.
        // Preserve groups and select only for this one demand. The preferred
        // empty list is incompatible with every fixed nonempty candidate.
        self.step(terms.len())?;
        let mut slots = terms.iter().enumerate().filter_map(|(index, term)| {
            self.empty_else(term.id)
                .map(|(_, empty, open)| (index, empty, open))
        });
        let Some((index, empty, open)) = slots.next() else {
            return Ok(terms);
        };
        if slots.next().is_some() {
            return Err(Error::Unsupported("multiple scanner preferences"));
        }
        self.step(terms.len())?;
        let mut explicit = None;
        for (at, term) in terms.iter().enumerate() {
            if at == index {
                continue;
            }
            let Expr::List(items, None) = &self.doc.nodes[term.id] else {
                return Err(Error::Conflict);
            };
            if explicit.replace(items.len()).is_some() {
                return Err(Error::Unsupported("multiple scanner else candidates"));
            }
        }
        terms[index].id = if explicit.unwrap_or(0) == 0 {
            empty
        } else {
            open
        };
        Ok(terms)
    }
}
