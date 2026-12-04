//! Checked source-record storage and transitions; CUE owns traversal and syntax.
use super::*;

#[derive(Clone, Copy, PartialEq, Eq)]
enum Stage {
    Selected,
    Named,
    CallOpened,
    CallTrivia,
    BodyOpened,
    BodyTrivia,
    Ready,
    LabelReady,
    LabelParsed,
    LabelTrivia,
    Colon,
    ValueParsed,
    Appended,
    Comma,
    Closed,
    CallClosed,
}

pub(super) struct SourceRecordState {
    stage: Stage,
    bare: bool,
    fields: Vec<Value>,
    key: Option<String>,
    binding: bool,
    quoted: bool,
    quoted_fields: Vec<String>,
    child: Option<Value>,
    embedded: Option<Value>,
    embedding: bool,
}

impl Frame<'_, '_> {
    fn record_error<T>() -> Result<T, Error> {
        Err(Error::ControlState {
            reason: "invalid source record stage",
        })
    }

    fn record_stage(&self, stage: Stage) -> Result<(), Error> {
        if !self.in_primary
            || !matches!(self.primary_state, Some(PrimaryState::IdentifierScanned(_)))
            || self.left.is_some()
            || !self
                .record_state
                .as_ref()
                .is_some_and(|state| state.stage == stage)
        {
            return Self::record_error();
        }
        Ok(())
    }

    fn record_state_mut(&mut self) -> Result<&mut SourceRecordState, Error> {
        self.record_state.as_mut().ok_or(Error::ControlState {
            reason: "missing source record state",
        })
    }

    fn record_candidate(&self) -> Result<Option<usize>, Error> {
        if !self.in_primary {
            return Self::record_error();
        }
        let Some(PrimaryState::IdentifierScanned(end)) = self.primary_state else {
            return Self::record_error();
        };
        if self.parser.grammar.package_fields
            && self.parser.source.as_bytes().get(self.parser.offset) == Some(&b'{')
        {
            return Ok(Some(self.parser.offset));
        }
        let Some(end) = end else { return Ok(None) };
        let Some(token) = self
            .parser
            .source
            .get(self.parser.offset..end)
            .filter(|_| end > self.parser.offset)
        else {
            return Self::record_error();
        };
        Ok(self
            .parser
            .grammar
            .record
            .as_ref()
            .filter(|record| record.token == token)
            .map(|_| end))
    }

    pub fn has_record(&self) -> Result<bool, Error> {
        if self.record_state.is_some() {
            return Self::record_error();
        }
        Ok(self.record_candidate()?.is_some())
    }

    /// Dispatch on this frame: no fuel refill and no native field loop.
    pub fn record(&mut self) -> Result<(), Error> {
        if !self.has_record()? || self.left.is_some() {
            return Self::record_error();
        }
        self.record_state = Some(SourceRecordState {
            stage: Stage::Selected,
            bare: self.record_candidate()? == Some(self.parser.offset),
            fields: Vec::new(),
            key: None,
            binding: false,
            quoted: false,
            quoted_fields: Vec::new(),
            child: None,
            embedded: None,
            embedding: false,
        });
        match self.parser.record_engine.clone() {
            Engine::Compiled(driver) => driver(self)?,
            Engine::Interpreted(program) => crate::pratt::interpret(&program, self)?,
        }
        if !matches!(self.primary_state, Some(PrimaryState::Done))
            || self.left.is_none()
            || self.record_state.is_some()
        {
            return Self::record_error();
        }
        Ok(())
    }

    pub fn advance_record(&mut self) -> Result<(), Error> {
        self.record_stage(Stage::Selected)?;
        let Some(end) = self.record_candidate()? else {
            return Self::record_error();
        };
        if !self.record_state_mut()?.bare {
            self.advance_primary(end)?;
        }
        self.record_state_mut()?.stage = Stage::Named;
        Ok(())
    }

    pub fn open_record_call(&mut self) -> Result<(), Error> {
        self.record_stage(Stage::Named)?;
        if !self.record_state_mut()?.bare {
            let scan = crate::scanner::call_open(self.parser.source, self.parser.offset)?;
            self.advance_primary(scan.offset)?;
        }
        self.record_state_mut()?.stage = Stage::CallOpened;
        Ok(())
    }

    pub fn record_whitespace(&mut self) -> Result<(), Error> {
        let (previous, stage) = match self.record_state.as_ref().map(|state| state.stage) {
            Some(Stage::CallOpened) => (Stage::CallOpened, Stage::CallTrivia),
            Some(stage @ (Stage::BodyOpened | Stage::Comma)) => (stage, Stage::BodyTrivia),
            _ => return Self::record_error(),
        };
        self.record_stage(previous)?;
        self.parser.whitespace()?;
        self.record_state_mut()?.stage = stage;
        Ok(())
    }

    pub fn open_record_body(&mut self) -> Result<(), Error> {
        self.record_stage(Stage::CallTrivia)?;
        let scan = crate::scanner::record_open(self.parser.source, self.parser.offset)?;
        self.advance_primary(scan.offset)?;
        self.record_state_mut()?.stage = Stage::BodyOpened;
        Ok(())
    }

    pub fn probe_record_end(&mut self) -> Result<(), Error> {
        self.record_stage(Stage::BodyTrivia)?;
        let scan = crate::scanner::record_close(self.parser.source, self.parser.offset)?;
        if scan.flag {
            self.advance_primary(scan.offset)?;
        }
        self.record_state_mut()?.stage = if scan.flag {
            Stage::Closed
        } else {
            Stage::Ready
        };
        Ok(())
    }

    pub fn has_record_field(&self) -> Result<bool, Error> {
        match self.record_state.as_ref().map(|state| state.stage) {
            Some(stage @ (Stage::Ready | Stage::Comma)) => {
                self.record_stage(stage)?;
                Ok(true)
            }
            Some(Stage::Closed) => {
                self.record_stage(Stage::Closed)?;
                Ok(false)
            }
            _ => Self::record_error(),
        }
    }

    pub fn require_record_label(&mut self) -> Result<(), Error> {
        self.record_stage(Stage::Ready)?;
        let embedding = self.record_state_mut()?.bare
            && self.parser.source.as_bytes().get(self.parser.offset) == Some(&b'{');
        self.record_state_mut()?.embedding = embedding;
        if !embedding && (!self.record_state_mut()?.bare || !self.ordinary_label_scan()?.flag) {
            let scan = crate::scanner::record_label(self.parser.source, self.parser.offset)?;
            if !scan.flag || scan.offset != self.parser.offset {
                return Self::record_error();
            }
        }
        self.record_state_mut()?.stage = Stage::LabelReady;
        Ok(())
    }

    pub fn parse_record_label(&mut self) -> Result<(), Error> {
        self.record_stage(Stage::LabelReady)?;
        if self.record_state_mut()?.embedding {
            self.record_state_mut()?.stage = Stage::LabelParsed;
            return Ok(());
        }
        let start = self.parser.offset;
        let identifier = if self.record_state_mut()?.bare {
            Some(self.ordinary_label_scan()?).filter(|scan| scan.flag)
        } else {
            None
        };
        let bare_label = identifier.is_some();
        let scan = match identifier {
            Some(scan) => scan,
            None => crate::scanner::string_literal(self.parser.source, start)?,
        };
        let Some(slice) = self
            .parser
            .source
            .get(start..scan.offset)
            .filter(|_| scan.offset > start)
        else {
            return Self::record_error();
        };
        let binding = bare_label
            && slice == "let"
            && self
                .parser
                .source
                .as_bytes()
                .get(scan.offset)
                .is_some_and(|b| matches!(b, b' ' | b'\t'))
            && !self.parser.source[scan.offset..]
                .trim_start_matches([' ', '\t'])
                .starts_with(':');
        let key = if binding {
            self.advance_primary(scan.offset)?;
            self.binding_name()?
        } else if bare_label {
            slice.to_owned()
        } else {
            decode_string_literal(slice).ok_or_else(|| Error::Source {
                offset: start,
                reason: "invalid string literal".to_owned(),
            })?
        };
        if !binding {
            self.advance_primary(scan.offset)?;
        }
        let state = self.record_state_mut()?;
        state.binding = binding;
        state.quoted = !bare_label;
        state.key = Some(key);
        state.stage = Stage::LabelParsed;
        Ok(())
    }

    pub fn record_label_trivia(&mut self) -> Result<(), Error> {
        self.record_stage(Stage::LabelParsed)?;
        self.parser.after_operand()?;
        self.record_state_mut()?.stage = Stage::LabelTrivia;
        Ok(())
    }

    pub fn record_colon(&mut self) -> Result<(), Error> {
        self.record_stage(Stage::LabelTrivia)?;
        if self.record_state_mut()?.embedding {
            // An embedded choice has no field label or colon.
        } else if self.record_state_mut()?.binding {
            self.binding_token(b'=')?;
        } else {
            let scan = crate::scanner::record_colon(self.parser.source, self.parser.offset)?;
            self.advance_primary(scan.offset)?;
        }
        self.record_state_mut()?.stage = Stage::Colon;
        Ok(())
    }

    pub fn parse_record_value(&mut self, minimum: u8) -> Result<(), Error> {
        self.record_stage(Stage::Colon)?;
        let child = if self.record_state_mut()?.embedding {
            if self.record_state_mut()?.embedded.is_some() {
                return self
                    .parser
                    .error("expected at most one embedded record choice");
            }
            let left = self.embedded_branch()?;
            self.parser.whitespace()?;
            let pipe = self.package_disjunction_scan()?;
            if !pipe.flag {
                return self.parser.error("expected pipe between embedded records");
            }
            self.advance_primary(pipe.offset)?;
            self.parser.whitespace()?;
            let right = self.embedded_branch()?;
            self.parser.node()?;
            Value::Array(vec![left, right])
        } else if self.record_state_mut()?.binding {
            let field = self.binding_name()?;
            self.binding_token(b'+')?;
            self.horizontal();
            let offset = self.parser.integer_literal()?;
            for _ in 0..3 {
                self.parser.node()?;
            }
            ast::binary(
                "packageLetOffset".into(),
                "field".into(),
                "offset".into(),
                field.into(),
                offset.into(),
            )
        } else if self.record_state_mut()?.bare {
            let engine = self.parser.engine.clone();
            self.parser
                .expression_control(minimum, self.depth + 1, true, engine)?
        } else {
            self.parser.expression(minimum, self.depth + 1)?
        };
        let state = self.record_state_mut()?;
        state.child = Some(child);
        state.stage = Stage::ValueParsed;
        Ok(())
    }

    fn embedded_branch(&mut self) -> Result<Value, Error> {
        if self.parser.source.as_bytes().get(self.parser.offset) != Some(&b'{') {
            return self
                .parser
                .error("expected inline record in embedded choice");
        }
        // Leave the choice separator to the enclosing record operation.
        let branch = self.parser.expression_control(
            u8::MAX,
            self.depth + 1,
            true,
            self.parser.engine.clone(),
        )?;
        if branch["kind"] != "packageRecord" {
            return self
                .parser
                .error("expected inline record in embedded choice");
        }
        Ok(branch)
    }

    // This package-only binding form has a deliberately fixed RHS shape.
    // Record traversal, separation, and accounting still use the same driver.
    fn horizontal(&mut self) {
        self.parser.offset += self.parser.source.as_bytes()[self.parser.offset..]
            .iter()
            .take_while(|b| matches!(b, b' ' | b'\t'))
            .count();
    }

    fn binding_name(&mut self) -> Result<String, Error> {
        self.horizontal();
        let start = self.parser.offset;
        let scan = self.ordinary_label_scan()?;
        if !scan.flag {
            return self.parser.error("expected package binding identifier");
        }
        self.advance_primary(scan.offset)?;
        Ok(self.parser.source[start..scan.offset].to_owned())
    }

    fn binding_token(&mut self, token: u8) -> Result<(), Error> {
        self.horizontal();
        if self.parser.source.as_bytes().get(self.parser.offset) != Some(&token) {
            return self.parser.error("expected let Name = field + integer");
        }
        self.advance_primary(self.parser.offset + 1)
    }

    pub fn append_record_field(&mut self) -> Result<(), Error> {
        self.record_stage(Stage::ValueParsed)?;
        let state = self.record_state_mut()?;
        if state.embedding {
            state.embedded = Some(state.child.take().ok_or(Error::ControlState {
                reason: "missing embedded record choice",
            })?);
            state.stage = Stage::Appended;
            return Ok(());
        }
        if state.fields.len() >= 64 {
            return self.parser.error("record exceeds 64 fields");
        }
        if state.key.is_none() || state.child.is_none() {
            return Self::record_error();
        }
        let key = state.key.take().ok_or(Error::ControlState {
            reason: "missing record key",
        })?;
        let child = state.child.take().ok_or(Error::ControlState {
            reason: "missing record child",
        })?;
        let quoted = state.bare && state.quoted;
        if quoted {
            state.quoted_fields.push(key.clone());
        }
        let mut field = ast::record_field(key, child);
        if quoted {
            // Consumed by package-scope admission, before any linking/copy charge.
            field["quoted"] = true.into();
        }
        state.fields.push(field);
        state.stage = Stage::Appended;
        Ok(())
    }

    pub fn advance_record_tail(&mut self) -> Result<(), Error> {
        self.record_stage(Stage::Appended)?;
        if self.record_state_mut()?.bare && self.record_line_boundary()? {
            self.record_state_mut()?.stage = Stage::Comma;
            return Ok(());
        }
        let scan = crate::scanner::record_tail(self.parser.source, self.parser.offset)?;
        self.advance_primary(scan.offset)?;
        self.record_state_mut()?.stage = if scan.flag {
            Stage::Closed
        } else {
            Stage::Comma
        };
        Ok(())
    }

    pub fn close_record_call(&mut self) -> Result<(), Error> {
        self.record_stage(Stage::Closed)?;
        if !self.record_state_mut()?.bare {
            let scan = crate::scanner::group_close(self.parser.source, self.parser.offset)?;
            self.advance_primary(scan.offset)?;
        }
        self.record_state_mut()?.stage = Stage::CallClosed;
        Ok(())
    }

    pub fn build_record(&mut self) -> Result<(), Error> {
        self.record_stage(Stage::CallClosed)?;
        let constructor = self
            .parser
            .grammar
            .record
            .clone()
            .ok_or(Error::ControlState {
                reason: "missing record constructor",
            })?;
        let state = self.record_state_mut()?;
        if state.key.is_some() || state.child.is_some() {
            return Self::record_error();
        }
        self.parser.node()?;
        let state = self.record_state.take().ok_or(Error::ControlState {
            reason: "missing source record state",
        })?;
        let needs_label_provenance = state.fields.iter().any(|field| {
            matches!(
                field["value"]["kind"].as_str(),
                Some("packageLetOffset" | "packageFieldBound")
            )
        });
        let mut node = ast::unary(
            if state.bare {
                "packageRecord".into()
            } else {
                constructor.kind
            },
            constructor.fields_field,
            Value::Array(state.fields),
        );
        if needs_label_provenance {
            node["quotedFields"] = serde_json::json!(state.quoted_fields);
        }
        if let Some(choice) = state.embedded {
            node["embeddedChoice"] = choice;
        }
        self.left = Some(node);
        self.primary_state = Some(PrimaryState::Done);
        Ok(())
    }
}

#[cfg(test)]
mod tests {
    use super::*;
    const GRAMMAR: &str = include_str!(concat!(env!("CUESTACEAN_BOOTSTRAP_JSON"), "/grammar.json"));

    #[test]
    fn stages_and_label_readiness() -> Result<(), Box<dyn std::error::Error>> {
        fn staged(frame: &mut Frame<'_, '_>) -> Result<(), Error> {
            assert!(frame.record().is_err());
            assert!(frame.build_record().is_err());
            frame.advance_record()?;
            assert!(frame.advance_record().is_err());
            frame.open_record_call()?;
            frame.record_whitespace()?;
            frame.open_record_body()?;
            frame.record_whitespace()?;
            frame.probe_record_end()?;
            assert!(frame.has_record_field()?);
            assert!(frame.parse_record_label().is_err());
            frame.require_record_label()?;
            assert!(frame.require_record_label().is_err());
            frame.parse_record_label()?;
            frame.record_label_trivia()?;
            frame.record_colon()?;
            frame.parse_record_value(0)?;
            assert!(frame.parse_record_value(0).is_err());
            frame.append_record_field()?;
            assert!(frame.append_record_field().is_err());
            frame.advance_record_tail()?;
            assert!(!frame.has_record_field()?);
            frame.close_record_call()?;
            frame.build_record()?;
            assert!(frame.record_state.is_none());
            assert_eq!(frame.parser.nodes, 2);
            Ok(())
        }
        parse_with_three_drivers(
            "close({\"x\":1})",
            GRAMMAR,
            generated::execute,
            generated_primary::execute,
            staged,
        )?;
        Ok(())
    }

    #[test]
    fn shared_fuel_and_unfinished_return() {
        fn identify(frame: &mut Frame<'_, '_>) -> Result<(), Error> {
            frame.whitespace()?;
            frame.scan_group()?;
            frame.scan_not()?;
            frame.scan_negation()?;
            frame.scan_bound()?;
            frame.scan_string()?;
            frame.scan_list()?;
            frame.scan_identifier()
        }
        fn primary(frame: &mut Frame<'_, '_>) -> Result<(), Error> {
            identify(frame)?;
            frame.fuel = 1;
            frame.record()
        }
        fn budget(frame: &mut Frame<'_, '_>) -> Result<(), Error> {
            frame.step()?;
            frame.step()
        }
        fn unfinished(frame: &mut Frame<'_, '_>) -> Result<(), Error> {
            frame.advance_record()
        }
        fn false_done(frame: &mut Frame<'_, '_>) -> Result<(), Error> {
            identify(frame)?;
            frame.record_state = Some(SourceRecordState {
                stage: Stage::Selected,
                bare: false,
                fields: Vec::new(),
                key: None,
                binding: false,
                quoted: false,
                quoted_fields: Vec::new(),
                child: None,
                embedded: None,
                embedding: false,
            });
            frame.left = Some(ast::atom("null".to_owned()));
            frame.primary_state = Some(PrimaryState::Done);
            Ok(())
        }
        let parse = |primary, record| {
            parse_with_three_drivers("close({})", GRAMMAR, generated::execute, primary, record)
        };
        assert!(matches!(parse(primary, budget), Err(Error::ControlBudget)));
        assert!(matches!(
            parse(primary, unfinished),
            Err(Error::ControlState { .. })
        ));
        assert!(matches!(
            parse(false_done, budget),
            Err(Error::ControlState { .. })
        ));
    }
}
