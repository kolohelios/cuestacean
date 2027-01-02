{
  description = "Cuestacean development and validation tools";

  inputs = {
    kolohelios-nix.url = "https://flakehub.com/f/kolohelios/kolohelios-nix/*.tar.gz";
    nixpkgs.follows = "kolohelios-nix/nixpkgs";
    shaka.url = "https://flakehub.com/f/kolohelios/shaka/*.tar.gz";
  };

  outputs =
    {
      kolohelios-nix,
      shaka,
      ...
    }:
    let
      inherit (import ./nix/lowering-fixtures.nix)
        filePrattFixtures
        filePrattNames
        vetPrattFixtures
        vetPrattNames
        prattFixtures
        prattNames
        unifyFixtures
        unifyNames
        loweringFixtures
        loweringNames
        ;
      inherit (import ./nix/scanner-builder-fixtures.nix { bootstrapRoot = ../../bootstrap; })
        scannerFixtures
        scannerNames
        builderFixtures
        builderNames
        builderExportFixtures
        builderExportNames
        ;
      exportFixtures = import ./nix/bootstrap-export-fixtures.nix {
        inherit
          filePrattFixtures
          vetPrattFixtures
          scannerFixtures
          builderFixtures
          prattFixtures
          unifyFixtures
          loweringFixtures
          ;
      };
      fixtureNames = builtins.concatStringsSep " " exportFixtures;
      inherit
        (import ./nix/instruction-operand-consumer-probes.nix {
          bootstrapRoot = ../../bootstrap;
          inherit instructionGroupConsumerProbe;
        })
        rightFieldConsumerProbe
        instructionOperandConsumerProbe
        ;
      # The dependent operand must be complete before ANY policy/context is loaded.
      inherit (import ./nix/instruction-consumer-gates.nix { bootstrapRoot = ../../bootstrap; })
        instructionOperandConsumer
        instructionModuleConsumer
        instructionRuntimeConsumer
        instructionCoreConsumer
        ;
      moduleCoreProbes = import ./nix/instruction-module-core-consumer-probes.nix;
      inherit (moduleCoreProbes) instructionModuleConsumerProbe;
      inherit (import ./nix/instruction-legacy-inverses.nix { bootstrapRoot = ../../bootstrap; })
        instructionModuleInverse
        instructionGroupInverse
        ;
      inherit (import ./nix/instruction-group-runtime-consumer-probes.nix)
        instructionRuntimeConsumerProbe
        instructionGroupConsumerProbe
        ;
      instructionCoreConsumerProbe =
        pkgs:
        moduleCoreProbes.instructionCoreConsumerProbe {
          inherit (pkgs) jq;
          coreCases = nativeInstructionCoreCases pkgs;
        };
      instructionCanonicalConsumer = pkgs: sources: instructionCanonicalConsumerFor pkgs sources false;
      instructionCanonicalConsumerFor =
        pkgs: sources: candidate:
        import ./nix/instruction-canonical-consumer.nix {
          inherit sources candidate;
          bootstrapRoot = ../../bootstrap;
          coreCases = nativeInstructionCoreCases pkgs;
          unaryTables = nativeInstructionUnaryTables pkgs;
        };
      instructionCanonicalVerification =
        pkgs: sources: candidate:
        import ./nix/instruction-canonical-checks.nix {
          inherit
            sources
            candidate
            instructionCoreConsumer
            instructionModuleConsumer
            rightFieldConsumerProbe
            instructionOperandConsumerProbe
            instructionRuntimeConsumerProbe
            ;
          bootstrapRoot = ../../bootstrap;
          canonicalConsumer = instructionCanonicalConsumerFor pkgs sources candidate;
          instructionCoreConsumerProbe = instructionCoreConsumerProbe pkgs;
          jsonExports = jsonExports pkgs;
          binaryRuntime = nativeInstructionBinaryRuntime pkgs;
          binaryTables = nativeInstructionBinaryTables pkgs;
          coreCases = nativeInstructionCoreCases pkgs;
          module = nativeInstructionModule pkgs;
          moduleControls = nativeInstructionModuleControls pkgs;
          moduleText = nativeInstructionModuleText pkgs;
          operandCases = nativeInstructionOperandCases pkgs;
          rightField = nativeInstructionRightField pkgs;
          rightOperand = nativeInstructionRightOperand pkgs;
          unaryTables = nativeInstructionUnaryTables pkgs;
        };
      delimiterPrograms =
        pkgs:
        import ./nix/delimiter-scanner-programs.nix {
          inherit pkgs;
          bootstrapRoot = ../../bootstrap;
          exporter = specExporter pkgs;
        };
      delimiterScannerRoundTrip =
        pkgs: candidateCue:
        import ./nix/delimiter-scanner-check.nix {
          inherit pkgs candidateCue;
          bootstrapRoot = ../../bootstrap;
          probe = (specExporterFor pkgs).delimiterProbe;
          programs = delimiterPrograms pkgs;
          exporter = specExporter pkgs;
          scanner = nativeScanCodegen pkgs;
          harness = ./delimiter-scanner-round-trip.rs;
        };
      makeJsonExports =
        pkgs: goCue:
        {
          prattMeetReference ? null,
          decimalMeet ? false,
          stringMeet ? false,
          instructionMeet ? false,
        }:
        import ./nix/bootstrap-exports.nix {
          inherit
            prattMeetReference
            decimalMeet
            stringMeet
            instructionMeet
            ;
          inherit
            pkgs
            goCue
            exportFixtures
            fixtureNames
            instructionCoreConsumer
            instructionModuleConsumer
            builderExportFixtures
            scannerFixtures
            ;
          bootstrapRoot = ../../bootstrap;
          toolingRoot = ./.;
          canonicalConsumer = instructionCanonicalConsumer pkgs;
          binaryTables = nativeInstructionBinaryTables pkgs;
          moduleText = nativeInstructionModuleText pkgs;
          instructionPolicy = nativeInstructionLoweringPolicy pkgs;
          prattPolicy = nativePrattLoweringPolicy pkgs;
          unifyPolicy = nativeUnifyLoweringPolicy pkgs;
          scanPolicy = nativeScanLoweringPolicy pkgs;
          metaPolicy = nativeMetaLoweringPolicy pkgs;
          astPolicy = nativeAstLoweringPolicy pkgs;
          builders = nativeBuilders pkgs;
          delimiterPrograms = delimiterPrograms pkgs;
          fileProfile = nativePrattProfilePolicy pkgs "file";
          vetProfile = nativePrattProfilePolicy pkgs "vet";
          sliceLower = nativeSliceLower pkgs;
          primaryMinimum = nativePrimaryMinimum pkgs;
          unaryTables = nativeInstructionUnaryTables pkgs;
          coreCases = nativeInstructionCoreCases pkgs;
        };

      rustPackage =
        pkgs:
        import ./nix/executor-base.nix {
          inherit pkgs;
          bootstrapRoot = ../../bootstrap;
        };

      inherit
        (import ./nix/default-oracles.nix {
          oracleSources = ../../bootstrap/oracles;
          inherit codegenSeed;
        })
        defaultObserver
        defaultTrace
        defaultObserverVerification
        ;

      clearArtifacts = import ./nix/clear-staged-artifacts.nix { inherit fixtureNames; };

      coreCodegenFor =
        pkgs:
        import ./nix/core-codegen.nix {
          inherit pkgs;
          bootstrapRoot = ../../bootstrap;
          astLoweringPolicy = nativeAstLoweringPolicy pkgs;
          metaLoweringPolicy = nativeMetaLoweringPolicy pkgs;
        };
      nativeCoreSources = pkgs: (coreCodegenFor pkgs).sources;
      nativeCorePolicies = pkgs: (coreCodegenFor pkgs).policies;
      nativeCodegenCore = pkgs: (coreCodegenFor pkgs).compiler;
      sourceCodegenTestsFor =
        pkgs: exports:
        import ./nix/source-codegen-tests.nix {
          inherit pkgs scannerFixtures;
          core = nativeCodegenCore pkgs;
          coreSources = nativeCoreSources pkgs;
          corePolicies = nativeCorePolicies pkgs;
          nativeBuilders = nativeBuilders pkgs;
          scanner = nativeScanCodegen pkgs;
          scannerSources = nativeScannerSources pkgs;
          scannerPolicies = nativeScannerPolicies pkgs;
          jsonExports = exports;
        };
      nativeCoreTests = pkgs: (sourceCodegenTestsFor pkgs (jsonExports pkgs)).coreTests;
      scannerCodegenFor =
        pkgs:
        import ./nix/scanner-codegen.nix {
          inherit pkgs;
          bootstrapRoot = ../../bootstrap;
          scanLoweringPolicy = nativeScanLoweringPolicy pkgs;
          metaLoweringPolicy = nativeMetaLoweringPolicy pkgs;
        };
      nativeScannerSources = pkgs: (scannerCodegenFor pkgs).sources;
      nativeScannerPolicies = pkgs: (scannerCodegenFor pkgs).policies;
      nativeScanCodegen = pkgs: (scannerCodegenFor pkgs).compiler;
      # Only verifier inputs vary; the native constructors stay fixed.
      compilerVerifierInputs =
        pkgs: candidate:
        let
          reviewed = jsonExports pkgs;
          vendor = pkgs.cue.goModules;
          candidateCue = if candidate == null then null else candidate.cue;
          oracle = import ./nix/verifier-cue.nix { inherit pkgs candidateCue; };
        in
        {
          inherit candidateCue;
          jsonExports = if candidate == null then reviewed else candidate.exports;
          extraForbidden =
            if candidate == null then
              ""
            else
              " ${reviewed} ${reviewed.drvPath} ${vendor} ${vendor.drvPath}${oracle.extraForbidden}";
        };
      nativeScannerVerification =
        pkgs: candidate:
        let
          inputs = compilerVerifierInputs pkgs candidate;
        in
        import ./nix/scanner-codegen-check.nix {
          inherit pkgs scannerNames;
          inherit (inputs) jsonExports extraForbidden;
          bootstrapRoot = ../../bootstrap;
          scanner = nativeScanCodegen pkgs;
          sources = nativeScannerSources pkgs;
          policies = nativeScannerPolicies pkgs;
          featureTests = (sourceCodegenTestsFor pkgs inputs.jsonExports).scannerTests;
          policyVerification = nativeScanLoweringPolicyVerification pkgs inputs.candidateCue;
          fullExecutor = executor pkgs;
          legacyCodegenSeed = legacyCodegenSeed pkgs;
          codegenSeed = codegenSeed pkgs;
          defaultObserver = defaultObserver pkgs;
          instructionCodegen = nativeInstructionCodegen pkgs;
          defaultTrace = defaultTrace pkgs;
        };
      unifierCodegenFor =
        pkgs:
        import ./nix/unifier-codegen.nix {
          inherit pkgs;
          bootstrapRoot = ../../bootstrap;
          unifyLoweringPolicy = nativeUnifyLoweringPolicy pkgs;
          metaLoweringPolicy = nativeMetaLoweringPolicy pkgs;
        };
      nativeUnifierSources = pkgs: (unifierCodegenFor pkgs).sources;
      nativeUnifierPolicies = pkgs: (unifierCodegenFor pkgs).policies;
      nativeUnifyCodegen = pkgs: (unifierCodegenFor pkgs).compiler;
      loweringCodegenTests = import ./nix/lowering-codegen-tests.nix;
      nativeUnifierTests =
        pkgs:
        loweringCodegenTests {
          inherit pkgs;
          core = nativeCodegenCore pkgs;
          compiler = nativeUnifyCodegen pkgs;
          sources = nativeUnifierSources pkgs;
          policies = nativeUnifierPolicies pkgs;
          pname = "cuestacean-native-unify-codegen-tests";
          home = "unifier-home";
          lowering = "unify-lowering";
          validateTool = ''test -r "$tool" && test -x "$tool"'';
        };
      nativeUnifierVerification =
        pkgs: candidate:
        let
          inputs = compilerVerifierInputs pkgs candidate;
        in
        import ./nix/unifier-codegen-check.nix {
          inherit pkgs unifyNames;
          inherit (inputs) jsonExports extraForbidden;
          unifier = nativeUnifyCodegen pkgs;
          sources = nativeUnifierSources pkgs;
          policies = nativeUnifierPolicies pkgs;
          featureTests = nativeUnifierTests pkgs;
          policyVerification = nativeUnifyLoweringPolicyVerification pkgs inputs.candidateCue;
          fullExecutor = executor pkgs;
          legacyCodegenSeed = legacyCodegenSeed pkgs;
          codegenSeed = codegenSeed pkgs;
          defaultObserver = defaultObserver pkgs;
          instructionCodegen = nativeInstructionCodegen pkgs;
          defaultTrace = defaultTrace pkgs;
          core = nativeCodegenCore pkgs;
          scanner = nativeScanCodegen pkgs;
          bootstrapRoot = ../../bootstrap;
        };
      prattCodegenFor =
        pkgs:
        import ./nix/pratt-codegen.nix {
          inherit pkgs;
          bootstrapRoot = ../../bootstrap;
          prattLoweringPolicy = nativePrattLoweringPolicy pkgs;
          metaLoweringPolicy = nativeMetaLoweringPolicy pkgs;
        };
      nativePrattSources = pkgs: (prattCodegenFor pkgs).sources;
      nativePrattPolicies = pkgs: (prattCodegenFor pkgs).policies;
      nativePrattCodegen = pkgs: (prattCodegenFor pkgs).compiler;
      nativePrattTests =
        pkgs:
        loweringCodegenTests {
          inherit pkgs;
          core = nativeCodegenCore pkgs;
          compiler = nativePrattCodegen pkgs;
          sources = nativePrattSources pkgs;
          policies = nativePrattPolicies pkgs;
          pname = "cuestacean-native-pratt-codegen-tests";
          home = "pratt-home";
          lowering = "pratt-lowering";
          validateTool = ''test -f "$tool" && test -r "$tool" && test -x "$tool"'';
        };
      nativePrattVerification =
        pkgs: candidate:
        let
          inputs = compilerVerifierInputs pkgs candidate;
        in
        import ./nix/pratt-codegen-check.nix {
          inherit
            pkgs
            prattNames
            filePrattNames
            vetPrattNames
            ;
          inherit (inputs) jsonExports extraForbidden;
          pratt = nativePrattCodegen pkgs;
          sources = nativePrattSources pkgs;
          policies = nativePrattPolicies pkgs;
          featureTests = nativePrattTests pkgs;
          policyVerification = nativePrattLoweringPolicyVerification pkgs inputs.candidateCue;
          fullExecutor = executor pkgs;
          legacyCodegenSeed = legacyCodegenSeed pkgs;
          codegenSeed = codegenSeed pkgs;
          defaultObserver = defaultObserver pkgs;
          instructionCodegen = nativeInstructionCodegen pkgs;
          defaultTrace = defaultTrace pkgs;
          core = nativeCodegenCore pkgs;
          scanner = nativeScanCodegen pkgs;
          unifier = nativeUnifyCodegen pkgs;
          bootstrapRoot = ../../bootstrap;
        };
      instructionCodegenFor =
        pkgs:
        import ./nix/instruction-codegen.nix {
          inherit pkgs;
          bootstrapRoot = ../../bootstrap;
          instructionLoweringPolicy = nativeInstructionLoweringPolicy pkgs;
          metaLoweringPolicy = nativeMetaLoweringPolicy pkgs;
        };
      nativeInstructionSources = pkgs: (instructionCodegenFor pkgs).sources;
      nativeInstructionPolicies = pkgs: (instructionCodegenFor pkgs).policies;
      nativeInstructionCodegen = pkgs: (instructionCodegenFor pkgs).compiler;
      nativeInstructionTests =
        pkgs:
        loweringCodegenTests {
          inherit pkgs;
          core = nativeCodegenCore pkgs;
          compiler = nativeInstructionCodegen pkgs;
          sources = nativeInstructionSources pkgs;
          policies = nativeInstructionPolicies pkgs;
          pname = "cuestacean-native-instruction-codegen-tests";
          home = "instruction-home";
          lowering = "lowering";
          validateTool = ''test -f "$tool"; test -r "$tool"; test -x "$tool"'';
        };
      nativeInstructionVerification =
        pkgs:
        import ./nix/instruction-codegen-check.nix {
          inherit pkgs;
          compiler = nativeInstructionCodegen pkgs;
          sources = nativeInstructionSources pkgs;
          policies = nativeInstructionPolicies pkgs;
          featureTests = nativeInstructionTests pkgs;
          policyVerification = nativeInstructionLoweringPolicyVerification pkgs null;
          instructionLoweringPolicy = nativeInstructionLoweringPolicy pkgs;
          metaLoweringPolicy = nativeMetaLoweringPolicy pkgs;
          executor = executor pkgs;
          jsonExports = jsonExports pkgs;
          legacyCodegenSeed = legacyCodegenSeed pkgs;
          codegenSeed = codegenSeed pkgs;
          defaultObserver = defaultObserver pkgs;
          defaultTrace = defaultTrace pkgs;
          core = nativeCodegenCore pkgs;
          scanner = nativeScanCodegen pkgs;
          unifier = nativeUnifyCodegen pkgs;
          pratt = nativePrattCodegen pkgs;
          bootstrapRoot = ../../bootstrap;
        };

      seedBuilders = import ./nix/codegen-seeds.nix;

      nativeCoreVerification =
        pkgs:
        import ./nix/core-codegen-check.nix {
          inherit pkgs builderExportNames;
          bootstrapRoot = ../../bootstrap;
          core = nativeCodegenCore pkgs;
          sources = nativeCoreSources pkgs;
          policies = nativeCorePolicies pkgs;
          featureTests = nativeCoreTests pkgs;
          jsonExports = jsonExports pkgs;
          executor = executor pkgs;
          legacyCodegenSeed = legacyCodegenSeed pkgs;
          codegenSeed = codegenSeed pkgs;
          defaultObserver = defaultObserver pkgs;
          instructionCodegen = nativeInstructionCodegen pkgs;
          defaultTrace = defaultTrace pkgs;
          nativeBuilders = nativeBuilders pkgs;
        };
      makeExecutor =
        pkgs: jsonExports:
        import ./nix/executor-build.nix {
          inherit
            pkgs
            clearArtifacts
            loweringNames
            scannerNames
            builderNames
            prattNames
            filePrattNames
            vetPrattNames
            unifyNames
            ;
          rustPackage = rustPackage pkgs;
          codegenSeed = codegenSeed pkgs;
          inherit jsonExports;
        };
      makeCodegenCheck =
        pkgs: compiler: jsonExports:
        import ./nix/bootstrap-codegen-check.nix {
          executor = compiler;
          inherit
            pkgs
            jsonExports
            loweringNames
            scannerNames
            builderNames
            prattNames
            filePrattNames
            vetPrattNames
            unifyNames
            ;
          ruleFixtures = ../../bootstrap/executor/tests/fixtures;
          generatedRoot = ../../bootstrap/generated;
        };
      specExporterFor =
        pkgs:
        import ./nix/spec-exporter.nix {
          inherit pkgs builderExportFixtures;
          bootstrapRoot = ../../bootstrap;
        };
      specSources = pkgs: (specExporterFor pkgs).sources;
      makeSpecExporter = pkgs: (specExporterFor pkgs).exporter;
      specTests = pkgs: (specExporterFor pkgs).tests (specExporter pkgs);
      demandPolicies =
        pkgs:
        import ./nix/demand-policies.nix {
          inherit pkgs;
          bootstrapRoot = ../../bootstrap;
          specExporter = specExporter pkgs;
        };
      nativeDemandPolicies = pkgs: (demandPolicies pkgs).nativeDemandPolicies;
      nativeDemandPolicyVerification =
        pkgs: candidateCue:
        (demandPolicies pkgs).verify {
          inherit candidateCue;
          jsonExports = jsonExports pkgs;
          executor = executor pkgs;
          defaultObserver = defaultObserver pkgs;
          defaultTrace = defaultTrace pkgs;
        };
      astIntegerPolicy =
        pkgs:
        import ./nix/ast-integer-policy.nix {
          inherit pkgs;
          bootstrapRoot = ../../bootstrap;
          specExporter = specExporter pkgs;
        };
      astIntegerPolicySources = pkgs: (astIntegerPolicy pkgs).sources;
      nativeAstIntegerPolicy = pkgs: (astIntegerPolicy pkgs).artifact;
      nativeAstIntegerPolicyVerification =
        pkgs: candidateCue:
        import ./nix/ast-integer-policy-check.nix {
          inherit pkgs builderNames candidateCue;
          bootstrapRoot = ../../bootstrap;
          astIntegerPolicy = astIntegerPolicy pkgs;
          specExporter = specExporter pkgs;
          jsonExports = jsonExports pkgs;
          executor = executor pkgs;
          defaultObserver = defaultObserver pkgs;
          defaultTrace = defaultTrace pkgs;
        };
      unifyLoweringPolicy =
        pkgs:
        import ./nix/unify-lowering-policy.nix {
          inherit pkgs;
          bootstrapRoot = ../../bootstrap;
          specExporter = specExporter pkgs;
        };
      nativeUnifyLoweringPolicy = pkgs: (unifyLoweringPolicy pkgs).artifact;
      unifyPolicyOracle =
        pkgs:
        import ./nix/unify-policy-oracle.nix {
          inherit pkgs unifyNames;
          bootstrapRoot = ../../bootstrap;
          jsonExports = jsonExports pkgs;
          nativePolicy = unifyLoweringPolicy pkgs;
        };
      nativeUnifyLoweringPolicyVerification =
        pkgs: candidateCue:
        import ./nix/unify-lowering-policy-check.nix {
          inherit pkgs candidateCue;
          nativePolicy = unifyLoweringPolicy pkgs;
          oracle = unifyPolicyOracle pkgs;
          specExporter = specExporter pkgs;
          jsonExports = jsonExports pkgs;
          executor = executor pkgs;
          legacyCodegenSeed = legacyCodegenSeed pkgs;
          codegenSeed = codegenSeed pkgs;
          defaultObserver = defaultObserver pkgs;
          nativeInstructionCodegen = nativeInstructionCodegen pkgs;
          defaultTrace = defaultTrace pkgs;
        };
      prattLoweringPolicy =
        pkgs:
        import ./nix/pratt-lowering-policy.nix {
          inherit pkgs;
          bootstrapRoot = ../../bootstrap;
          specExporter = specExporter pkgs;
          prattTableSources = prattTableSources pkgs;
          nativePrattTables = nativePrattTables pkgs;
        };
      nativePrattProfilePolicy = pkgs: (prattLoweringPolicy pkgs).profile;
      prattProfileCheck =
        pkgs: oracle:
        import ./nix/pratt-profile-check.nix (
          {
            inherit pkgs;
            bootstrapRoot = ../../bootstrap;
            testScript = ./test-pratt-profile-overlays.sh;
            loweringPolicy = nativePrattLoweringPolicy pkgs;
            fileProfile = nativePrattProfilePolicy pkgs "file";
            vetProfile = nativePrattProfilePolicy pkgs "vet";
            specExporter = specExporter pkgs;
            prattCodegen = nativePrattCodegen pkgs;
            jsonExports = jsonExports pkgs;
          }
          // oracle
        );
      nativePrattLoweringPolicy = pkgs: (prattLoweringPolicy pkgs).artifact;
      nativePrattLoweringPolicyVerification =
        pkgs: candidateCue:
        import ./nix/pratt-lowering-policy-check.nix {
          inherit pkgs prattNames candidateCue;
          bootstrapRoot = ../../bootstrap;
          nativePolicy = prattLoweringPolicy pkgs;
          specExporter = specExporter pkgs;
          exporterSources = specSources pkgs false;
          prattTables = nativePrattTables pkgs;
          tableSources = prattTableSources pkgs;
          jsonExports = jsonExports pkgs;
          executor = executor pkgs;
          legacyCodegenSeed = legacyCodegenSeed pkgs;
          codegenSeed = codegenSeed pkgs;
          defaultObserver = defaultObserver pkgs;
          nativeInstructionCodegen = nativeInstructionCodegen pkgs;
          defaultTrace = defaultTrace pkgs;
        };
      instructionTables =
        pkgs:
        import ./nix/instruction-tables.nix {
          inherit pkgs;
          bootstrapRoot = ../../bootstrap;
          specExporter = specExporter pkgs;
        };
      nativeInstructionBinaryTables = pkgs: (instructionTables pkgs).binary.artifact;
      instructionOverrideFixtures =
        pkgs:
        import ./nix/instruction-override-fixtures.nix {
          inherit (pkgs) lib;
          validRoot = ../../bootstrap/tests/valid;
        };
      nativeInstructionBinaryTablesVerification =
        pkgs: candidateCue:
        import ./nix/instruction-binary-tables-check.nix {
          inherit
            pkgs
            candidateCue
            loweringNames
            rightFieldConsumerProbe
            instructionOperandConsumerProbe
            instructionRuntimeConsumerProbe
            ;
          bootstrapRoot = ../../bootstrap;
          tables = (instructionTables pkgs).binary;
          jsonExports = jsonExports pkgs;
          executor = executor pkgs;
          legacyCodegenSeed = legacyCodegenSeed pkgs;
          codegenSeed = codegenSeed pkgs;
          defaultObserver = defaultObserver pkgs;
          nativeInstructionCodegen = nativeInstructionCodegen pkgs;
          defaultTrace = defaultTrace pkgs;
          exporterSources = specSources pkgs false;
          specExporter = specExporter pkgs;
          nativeCodegenCore = nativeCodegenCore pkgs;
          instructionCoreConsumerProbe = instructionCoreConsumerProbe pkgs;
          instructionOverrideFixtures = instructionOverrideFixtures pkgs;
          oracleComparisons = import ./nix/instruction-binary-tables-oracle.nix {
            inherit pkgs instructionCoreConsumer instructionOperandConsumer;
            candidate = candidateCue != null;
            bootstrapRoot = ../../bootstrap;
            tableSources = (instructionTables pkgs).binary.sources;
          };
        };
      nativeInstructionUnaryTables = pkgs: (instructionTables pkgs).unary.artifact;
      nativeInstructionUnaryTablesVerification =
        pkgs: candidateCue:
        import ./nix/instruction-unary-tables-check.nix {
          inherit pkgs loweringNames candidateCue;
          bootstrapRoot = ../../bootstrap;
          tables = (instructionTables pkgs).unary;
          jsonExports = jsonExports pkgs;
          executor = executor pkgs;
          legacyCodegenSeed = legacyCodegenSeed pkgs;
          codegenSeed = codegenSeed pkgs;
          defaultObserver = defaultObserver pkgs;
          nativeInstructionCodegen = nativeInstructionCodegen pkgs;
          defaultTrace = defaultTrace pkgs;
          exporterSources = specSources pkgs false;
          specExporter = specExporter pkgs;
          nativeCodegenCore = nativeCodegenCore pkgs;
          oracleComparisons = import ./nix/instruction-unary-tables-oracle.nix {
            inherit instructionOperandConsumer instructionCoreConsumer rightFieldConsumerProbe;
            inherit pkgs;
            candidate = candidateCue != null;
            inherit instructionOperandConsumerProbe instructionRuntimeConsumerProbe;
            bootstrapRoot = ../../bootstrap;
            tables = (instructionTables pkgs).unary;
            jsonExports = jsonExports pkgs;
            instructionCoreConsumerProbe = instructionCoreConsumerProbe pkgs;
          };
        };
      instructionLoweringPolicy =
        pkgs:
        import ./nix/instruction-lowering-policy.nix {
          inherit pkgs;
          bootstrapRoot = ../../bootstrap;
          specExporter = specExporter pkgs;
          nativeInstructionOperandCases = nativeInstructionOperandCases pkgs;
          nativeInstructionBinaryTables = nativeInstructionBinaryTables pkgs;
          nativeInstructionBinaryRuntime = nativeInstructionBinaryRuntime pkgs;
          nativeInstructionCoreCases = nativeInstructionCoreCases pkgs;
          nativeInstructionUnaryTables = nativeInstructionUnaryTables pkgs;
          nativeInstructionModule = nativeInstructionModule pkgs;
        };
      nativeInstructionLoweringPolicy = pkgs: (instructionLoweringPolicy pkgs).artifact;
      nativeInstructionLoweringPolicyVerification =
        pkgs: candidateCue:
        import ./nix/instruction-lowering-policy-check.nix {
          inherit pkgs candidateCue;
          schema = ../../bootstrap/schema.cue;
          nativePolicy = instructionLoweringPolicy pkgs;
          canonicalConsumer = instructionCanonicalVerification pkgs (specSources pkgs true) (
            candidateCue != null
          );
          coreConsumer = instructionCoreConsumer;
          moduleConsumer = instructionModuleConsumer;
          proofConsumer = instructionCanonicalConsumerFor pkgs (specSources pkgs true) (candidateCue != null);
          exporterSources = specSources pkgs false;
          canonicalSources = specSources pkgs true;
          specExporter = specExporter pkgs;
          jsonExports = jsonExports pkgs;
          executor = executor pkgs;
          legacyCodegenSeed = legacyCodegenSeed pkgs;
          codegenSeed = codegenSeed pkgs;
          defaultObserver = defaultObserver pkgs;
          defaultTrace = defaultTrace pkgs;
          nativeInstructionCodegen = nativeInstructionCodegen pkgs;
          nativeCodegenCore = nativeCodegenCore pkgs;
          nativeInstructionOperandCases = nativeInstructionOperandCases pkgs;
          nativeInstructionBinaryTables = nativeInstructionBinaryTables pkgs;
          nativeInstructionBinaryRuntime = nativeInstructionBinaryRuntime pkgs;
          nativeInstructionCoreCases = nativeInstructionCoreCases pkgs;
          nativeInstructionUnaryTables = nativeInstructionUnaryTables pkgs;
          nativeInstructionModule = nativeInstructionModule pkgs;
        };
      instructionModule =
        pkgs:
        import ./nix/instruction-module.nix {
          inherit pkgs;
          bootstrapRoot = ../../bootstrap;
          specExporter = specExporter pkgs;
          nativeInstructionModuleText = nativeInstructionModuleText pkgs;
          nativeInstructionModuleControls = nativeInstructionModuleControls pkgs;
        };
      nativeInstructionModule = pkgs: (instructionModule pkgs).artifact;
      nativeInstructionModuleVerification =
        pkgs: candidateCue:
        import ./nix/instruction-module-check.nix {
          inherit
            pkgs
            candidateCue
            instructionCoreConsumer
            instructionModuleConsumer
            instructionModuleInverse
            instructionModuleConsumerProbe
            ;
          bootstrapRoot = ../../bootstrap;
          module = instructionModule pkgs;
          canonicalSources = specSources pkgs true;
          canonicalConsumer = instructionCanonicalConsumer pkgs (specSources pkgs true);
          exporterSources = specSources pkgs false;
          moduleText = nativeInstructionModuleText pkgs;
          moduleControls = nativeInstructionModuleControls pkgs;
          loweringVerification = nativeInstructionLoweringPolicyVerification pkgs null;
          unaryTables = nativeInstructionUnaryTables pkgs;
          rightField = nativeInstructionRightField pkgs;
          rightOperand = nativeInstructionRightOperand pkgs;
          operandCases = nativeInstructionOperandCases pkgs;
          binaryRuntime = nativeInstructionBinaryRuntime pkgs;
          binaryTables = nativeInstructionBinaryTables pkgs;
          coreCases = nativeInstructionCoreCases pkgs;
          jsonExports = jsonExports pkgs;
          executor = executor pkgs;
          legacyCodegenSeed = legacyCodegenSeed pkgs;
          codegenSeed = codegenSeed pkgs;
          defaultObserver = defaultObserver pkgs;
          nativeInstructionCodegen = nativeInstructionCodegen pkgs;
          defaultTrace = defaultTrace pkgs;
          specExporter = specExporter pkgs;
          nativeCodegenCore = nativeCodegenCore pkgs;
        };
      instructionModuleInputs =
        pkgs:
        import ./nix/instruction-module-inputs.nix {
          inherit pkgs;
          bootstrapRoot = ../../bootstrap;
          specExporter = specExporter pkgs;
        };
      nativeInstructionModuleText = pkgs: (instructionModuleInputs pkgs).text.artifact;
      nativeInstructionModuleTextVerification =
        pkgs: candidateCue:
        import ./nix/instruction-module-text-check.nix {
          inherit
            pkgs
            candidateCue
            instructionOperandConsumer
            instructionCoreConsumer
            rightFieldConsumerProbe
            instructionOperandConsumerProbe
            instructionRuntimeConsumerProbe
            ;
          bootstrapRoot = ../../bootstrap;
          moduleText = (instructionModuleInputs pkgs).text;
          exporterSources = specSources pkgs false;
          jsonExports = jsonExports pkgs;
          executor = executor pkgs;
          legacyCodegenSeed = legacyCodegenSeed pkgs;
          codegenSeed = codegenSeed pkgs;
          defaultObserver = defaultObserver pkgs;
          nativeInstructionCodegen = nativeInstructionCodegen pkgs;
          defaultTrace = defaultTrace pkgs;
          specExporter = specExporter pkgs;
          instructionCoreConsumerProbe = instructionCoreConsumerProbe pkgs;
          overrideFixtures = instructionOverrideFixtures pkgs;
        };
      sliceLower =
        pkgs:
        import ./nix/slice-lower.nix {
          inherit pkgs;
          bootstrapRoot = ../../bootstrap;
          specExporter = specExporter pkgs;
        };
      sliceLowerSources = pkgs: (sliceLower pkgs).sources;
      nativeSliceLower = pkgs: (sliceLower pkgs).artifact;
      nativeSliceLowerVerification =
        pkgs: candidateCue:
        import ./nix/slice-lower-check.nix {
          inherit pkgs candidateCue;
          bootstrapRoot = ../../bootstrap;
          toolingRoot = ./.;
          sliceLower = sliceLower pkgs;
          specExporter = specExporter pkgs;
          exporterSources = specSources pkgs false;
          jsonExports = jsonExports pkgs;
          executor = executor pkgs;
          legacyCodegenSeed = legacyCodegenSeed pkgs;
          codegenSeed = codegenSeed pkgs;
          defaultObserver = defaultObserver pkgs;
          defaultTrace = defaultTrace pkgs;
          nativeCodegenCore = nativeCodegenCore pkgs;
          nativeScanCodegen = nativeScanCodegen pkgs;
          nativeUnifyCodegen = nativeUnifyCodegen pkgs;
          nativePrattCodegen = nativePrattCodegen pkgs;
          nativeInstructionCodegen = nativeInstructionCodegen pkgs;
        };
      primaryMinimum =
        pkgs: kind:
        import ./nix/primary-minimum.nix {
          inherit pkgs kind;
          bootstrapRoot = ../../bootstrap;
          specExporter = specExporter pkgs;
        };
      primaryMinimumSources = pkgs: kind: (primaryMinimum pkgs kind).sources;
      nativePrimaryMinimum = pkgs: kind: (primaryMinimum pkgs kind).artifact;
      primaryMinimumBuildClosure = pkgs: kind: (primaryMinimum pkgs kind).buildClosure;
      primaryMinimaCheck =
        pkgs: candidateCue:
        import ./nix/primary-minima-check.nix {
          inherit pkgs candidateCue;
          bootstrapRoot = ../../bootstrap;
          toolingRoot = ./.;
          primaryMinimum = primaryMinimum pkgs;
          specExporter = specExporter pkgs;
          exporterSources = specSources pkgs false;
          jsonExports = jsonExports pkgs;
          executor = executor pkgs;
          legacyCodegenSeed = legacyCodegenSeed pkgs;
          codegenSeed = codegenSeed pkgs;
          defaultObserver = defaultObserver pkgs;
          defaultTrace = defaultTrace pkgs;
          nativeCodegenCore = nativeCodegenCore pkgs;
          nativeScanCodegen = nativeScanCodegen pkgs;
          nativeUnifyCodegen = nativeUnifyCodegen pkgs;
          nativePrattCodegen = nativePrattCodegen pkgs;
          nativeInstructionCodegen = nativeInstructionCodegen pkgs;
        };
      primaryMinimaVerificationSources = pkgs: (primaryMinimaCheck pkgs null).sources;
      nativePrimaryMinimaVerification =
        pkgs: candidateCue: (primaryMinimaCheck pkgs candidateCue).verification;
      primaryRuntimeChecks =
        pkgs:
        import ./nix/primary-minima-runtime.nix {
          executor = executor pkgs;
          toolingRoot = ./.;
        };
      primaryMinimaRuntime =
        pkgs: (primaryRuntimeChecks pkgs).primary (nativePrimaryMinimaVerification pkgs null);
      primaryControlMinimaCheck =
        pkgs: candidateCue:
        import ./nix/primary-control-minima-check.nix {
          inherit pkgs candidateCue;
          bootstrapRoot = ../../bootstrap;
          toolingRoot = ./.;
          primaryMinimum = primaryMinimum pkgs;
          exporterSources = specSources pkgs false;
          sliceLower = sliceLower pkgs;
          specExporter = specExporter pkgs;
          jsonExports = jsonExports pkgs;
          executor = executor pkgs;
          legacyCodegenSeed = legacyCodegenSeed pkgs;
          codegenSeed = codegenSeed pkgs;
          defaultObserver = defaultObserver pkgs;
          defaultTrace = defaultTrace pkgs;
          nativeCodegenCore = nativeCodegenCore pkgs;
          nativeScanCodegen = nativeScanCodegen pkgs;
          nativeUnifyCodegen = nativeUnifyCodegen pkgs;
          nativePrattCodegen = nativePrattCodegen pkgs;
          nativeInstructionCodegen = nativeInstructionCodegen pkgs;
          primaryMinimaVerificationSources = primaryMinimaVerificationSources pkgs;
        };
      primaryControlMinimaSources = pkgs: (primaryControlMinimaCheck pkgs null).sources;
      nativePrimaryControlMinimaVerification =
        pkgs: candidateCue: (primaryControlMinimaCheck pkgs candidateCue).verification;
      primaryControlMinimaRuntime =
        pkgs: (primaryRuntimeChecks pkgs).control (nativePrimaryControlMinimaVerification pkgs null);
      prattMinima =
        pkgs: candidateCue:
        import ./nix/pratt-minima-evidence.nix {
          inherit pkgs candidateCue;
          bootstrapRoot = ../../bootstrap;
          toolingRoot = ./.;
          specExporter = specExporter pkgs;
          nativePrattCodegen = nativePrattCodegen pkgs;
          jsonExports = jsonExports pkgs;
          indexMinimum = nativePrimaryMinimum pkgs "pratt-index";
          sliceMinimum = nativePrimaryMinimum pkgs "pratt-slice";
        };
      prattMinimaEvidence = pkgs: (prattMinima pkgs null).evidence;
      nativePrattMinimaVerification =
        pkgs: candidateCue:
        import ./nix/pratt-minima-check.nix {
          inherit pkgs candidateCue;
          bootstrapRoot = ../../bootstrap;
          toolingRoot = ./.;
          primaryMinimum = primaryMinimum pkgs;
          specExporter = specExporter pkgs;
          exporterSources = specSources pkgs false;
          jsonExports = jsonExports pkgs;
          executor = executor pkgs;
          legacyCodegenSeed = legacyCodegenSeed pkgs;
          codegenSeed = codegenSeed pkgs;
          defaultObserver = defaultObserver pkgs;
          defaultTrace = defaultTrace pkgs;
          nativeCodegenCore = nativeCodegenCore pkgs;
          nativeScanCodegen = nativeScanCodegen pkgs;
          nativeUnifyCodegen = nativeUnifyCodegen pkgs;
          nativePrattCodegen = nativePrattCodegen pkgs;
          nativeInstructionCodegen = nativeInstructionCodegen pkgs;
          sliceLower = sliceLower pkgs;
          prattMinima = prattMinima pkgs candidateCue;
          primaryControlMinimaSources = primaryControlMinimaSources pkgs;
          primaryMinimaVerificationSources = primaryMinimaVerificationSources pkgs;
        };
      prattMinimaRuntime =
        pkgs: row:
        import ./nix/pratt-minima-runtime.nix {
          inherit row;
          executor = executor pkgs;
          evidence = prattMinimaEvidence pkgs;
          runtimeTest = ./pratt-minima-runtime.rs;
        };
      nativeInstructionModuleControls = pkgs: (instructionModuleInputs pkgs).controls.artifact;
      nativeInstructionModuleControlsVerification =
        pkgs: candidateCue:
        import ./nix/instruction-module-controls-check.nix {
          inherit
            pkgs
            candidateCue
            instructionOperandConsumer
            instructionCoreConsumer
            rightFieldConsumerProbe
            instructionOperandConsumerProbe
            instructionRuntimeConsumerProbe
            loweringNames
            ;
          bootstrapRoot = ../../bootstrap;
          controls = (instructionModuleInputs pkgs).controls;
          exporterSources = specSources pkgs false;
          jsonExports = jsonExports pkgs;
          executor = executor pkgs;
          legacyCodegenSeed = legacyCodegenSeed pkgs;
          codegenSeed = codegenSeed pkgs;
          defaultObserver = defaultObserver pkgs;
          nativeInstructionCodegen = nativeInstructionCodegen pkgs;
          defaultTrace = defaultTrace pkgs;
          specExporter = specExporter pkgs;
          nativeCodegenCore = nativeCodegenCore pkgs;
          instructionCoreConsumerProbe = instructionCoreConsumerProbe pkgs;
        };
      instructionCoreCases =
        pkgs:
        import ./nix/instruction-core-cases.nix {
          inherit pkgs;
          bootstrapRoot = ../../bootstrap;
          specExporter = specExporter pkgs;
        };
      nativeInstructionCoreCases = pkgs: (instructionCoreCases pkgs).artifact;
      nativeInstructionCoreCasesVerification =
        pkgs: candidateCue:
        import ./nix/instruction-core-cases-check.nix {
          inherit
            pkgs
            candidateCue
            loweringNames
            instructionOperandConsumerProbe
            instructionRuntimeConsumerProbe
            ;
          bootstrapRoot = ../../bootstrap;
          coreCases = instructionCoreCases pkgs;
          jsonExports = jsonExports pkgs;
          executor = executor pkgs;
          legacyCodegenSeed = legacyCodegenSeed pkgs;
          codegenSeed = codegenSeed pkgs;
          defaultObserver = defaultObserver pkgs;
          nativeInstructionCodegen = nativeInstructionCodegen pkgs;
          defaultTrace = defaultTrace pkgs;
          exporterSources = specSources pkgs false;
          specExporter = specExporter pkgs;
          nativeCodegenCore = nativeCodegenCore pkgs;
          instructionCoreConsumerProbe = instructionCoreConsumerProbe pkgs;
          overrideFixtures = instructionOverrideFixtures pkgs;
          oracleComparisons = import ./nix/instruction-core-cases-oracle.nix {
            inherit pkgs instructionCoreConsumer instructionOperandConsumer;
            candidate = candidateCue != null;
            bootstrapRoot = ../../bootstrap;
            coreSources = (instructionCoreCases pkgs).sources;
          };
        };
      instructionRightField =
        pkgs:
        import ./nix/instruction-right-field.nix {
          inherit pkgs;
          bootstrapRoot = ../../bootstrap;
          specExporter = specExporter pkgs;
        };
      nativeInstructionRightField = pkgs: (instructionRightField pkgs).artifact;
      nativeInstructionRightFieldVerification =
        pkgs: candidateCue:
        import ./nix/instruction-right-field-check.nix {
          inherit
            pkgs
            candidateCue
            instructionCoreConsumer
            instructionRuntimeConsumer
            instructionRuntimeConsumerProbe
            instructionOperandConsumerProbe
            loweringNames
            ;
          bootstrapRoot = ../../bootstrap;
          rightField = instructionRightField pkgs;
          jsonExports = jsonExports pkgs;
          executor = executor pkgs;
          legacyCodegenSeed = legacyCodegenSeed pkgs;
          codegenSeed = codegenSeed pkgs;
          defaultObserver = defaultObserver pkgs;
          nativeInstructionCodegen = nativeInstructionCodegen pkgs;
          defaultTrace = defaultTrace pkgs;
          exporterSources = specSources pkgs false;
          specExporter = specExporter pkgs;
          nativeCodegenCore = nativeCodegenCore pkgs;
          instructionCoreConsumerProbe = instructionCoreConsumerProbe pkgs;
        };
      instructionRightOperand =
        pkgs:
        import ./nix/instruction-right-operand.nix {
          inherit pkgs;
          bootstrapRoot = ../../bootstrap;
          specExporter = specExporter pkgs;
          nativeInstructionRightField = nativeInstructionRightField pkgs;
        };
      instructionOperandSources = pkgs: (instructionRightOperand pkgs).sources;
      nativeInstructionRightOperand = pkgs: (instructionRightOperand pkgs).artifact;
      nativeInstructionRightOperandVerification =
        pkgs: candidateCue:
        import ./nix/instruction-right-operand-check.nix {
          inherit
            pkgs
            candidateCue
            instructionCoreConsumer
            instructionRuntimeConsumer
            instructionGroupInverse
            instructionOperandConsumerProbe
            instructionRuntimeConsumerProbe
            ;
          bootstrapRoot = ../../bootstrap;
          rightOperand = instructionRightOperand pkgs;
          jsonExports = jsonExports pkgs;
          executor = executor pkgs;
          legacyCodegenSeed = legacyCodegenSeed pkgs;
          codegenSeed = codegenSeed pkgs;
          defaultObserver = defaultObserver pkgs;
          nativeInstructionCodegen = nativeInstructionCodegen pkgs;
          defaultTrace = defaultTrace pkgs;
          exporterSources = specSources pkgs false;
          specExporter = specExporter pkgs;
          nativeCodegenCore = nativeCodegenCore pkgs;
        };
      instructionOperandCases =
        pkgs:
        import ./nix/instruction-operand-cases.nix {
          inherit pkgs;
          bootstrapRoot = ../../bootstrap;
          specExporter = specExporter pkgs;
          nativeInstructionRightOperand = nativeInstructionRightOperand pkgs;
        };
      instructionOperandCaseSources = pkgs: (instructionOperandCases pkgs).sources;
      nativeInstructionOperandCases = pkgs: (instructionOperandCases pkgs).artifact;
      nativeInstructionOperandCasesVerification =
        pkgs: candidateCue:
        import ./nix/instruction-operand-cases-check.nix {
          inherit
            pkgs
            candidateCue
            instructionCoreConsumer
            instructionRuntimeConsumer
            instructionGroupConsumerProbe
            instructionRuntimeConsumerProbe
            ;
          bootstrapRoot = ../../bootstrap;
          group = instructionOperandCases pkgs;
          operandSources = instructionOperandSources pkgs;
          binaryTables = nativeInstructionBinaryTables pkgs;
          jsonExports = jsonExports pkgs;
          executor = executor pkgs;
          legacyCodegenSeed = legacyCodegenSeed pkgs;
          codegenSeed = codegenSeed pkgs;
          defaultObserver = defaultObserver pkgs;
          nativeInstructionCodegen = nativeInstructionCodegen pkgs;
          defaultTrace = defaultTrace pkgs;
          exporterSources = specSources pkgs false;
          specExporter = specExporter pkgs;
          nativeCodegenCore = nativeCodegenCore pkgs;
        };
      instructionBinaryRuntime =
        pkgs:
        import ./nix/instruction-binary-runtime.nix {
          inherit pkgs;
          bootstrapRoot = ../../bootstrap;
          specExporter = specExporter pkgs;
          nativeInstructionBinaryTables = nativeInstructionBinaryTables pkgs;
          nativeInstructionOperandCases = nativeInstructionOperandCases pkgs;
          nativeInstructionRightOperand = nativeInstructionRightOperand pkgs;
        };
      nativeInstructionBinaryRuntime = pkgs: (instructionBinaryRuntime pkgs).artifact;
      nativeInstructionBinaryRuntimeVerification =
        pkgs: candidateCue:
        import ./nix/instruction-binary-runtime-check.nix {
          inherit candidateCue;
          inherit
            pkgs
            instructionCoreConsumer
            instructionModuleConsumer
            instructionRuntimeConsumerProbe
            ;
          bootstrapRoot = ../../bootstrap;
          runtime = instructionBinaryRuntime pkgs;
          groupSources = instructionOperandCaseSources pkgs;
          operandSources = instructionOperandSources pkgs;
          jsonExports = jsonExports pkgs;
          executor = executor pkgs;
          legacyCodegenSeed = legacyCodegenSeed pkgs;
          codegenSeed = codegenSeed pkgs;
          defaultObserver = defaultObserver pkgs;
          nativeInstructionCodegen = nativeInstructionCodegen pkgs;
          defaultTrace = defaultTrace pkgs;
          exporterSources = specSources pkgs false;
          specExporter = specExporter pkgs;
          nativeCodegenCore = nativeCodegenCore pkgs;
        };
      prattTables =
        pkgs:
        import ./nix/pratt-tables.nix {
          inherit pkgs;
          bootstrapRoot = ../../bootstrap;
          specExporter = specExporter pkgs;
        };
      prattTableSources = pkgs: (prattTables pkgs).sources;
      nativePrattTables = pkgs: (prattTables pkgs).artifact;
      nativePrattTablesVerification =
        pkgs: candidateCue:
        import ./nix/pratt-tables-check.nix {
          inherit pkgs prattNames candidateCue;
          bootstrapRoot = ../../bootstrap;
          tables = prattTables pkgs;
          specExporter = specExporter pkgs;
          exporterSources = specSources pkgs false;
          jsonExports = jsonExports pkgs;
          executor = executor pkgs;
          legacyCodegenSeed = legacyCodegenSeed pkgs;
          codegenSeed = codegenSeed pkgs;
          defaultObserver = defaultObserver pkgs;
          nativeInstructionCodegen = nativeInstructionCodegen pkgs;
          defaultTrace = defaultTrace pkgs;
        };
      scanLoweringPolicy =
        pkgs:
        import ./nix/scan-lowering-policy.nix {
          inherit pkgs;
          bootstrapRoot = ../../bootstrap;
          specExporter = specExporter pkgs;
        };
      nativeScanLoweringPolicy = pkgs: (scanLoweringPolicy pkgs).artifact;
      nativeScanLoweringPolicyVerification =
        pkgs: candidateCue:
        import ./nix/scan-lowering-policy-check.nix {
          inherit pkgs scannerNames candidateCue;
          bootstrapRoot = ../../bootstrap;
          nativePolicy = scanLoweringPolicy pkgs;
          specExporter = specExporter pkgs;
          jsonExports = jsonExports pkgs;
          executor = executor pkgs;
          legacyCodegenSeed = legacyCodegenSeed pkgs;
          codegenSeed = codegenSeed pkgs;
          defaultObserver = defaultObserver pkgs;
          nativeInstructionCodegen = nativeInstructionCodegen pkgs;
          defaultTrace = defaultTrace pkgs;
        };
      metaLoweringPolicy =
        pkgs:
        import ./nix/meta-lowering-policy.nix {
          inherit pkgs;
          bootstrapRoot = ../../bootstrap;
          specExporter = specExporter pkgs;
        };
      nativeMetaLoweringPolicy = pkgs: (metaLoweringPolicy pkgs).artifact;
      nativeMetaLoweringPolicyVerification =
        pkgs: candidateCue:
        import ./nix/meta-lowering-policy-check.nix {
          inherit pkgs candidateCue;
          bootstrapRoot = ../../bootstrap;
          nativePolicy = metaLoweringPolicy pkgs;
          specExporter = specExporter pkgs;
          jsonExports = jsonExports pkgs;
          executor = executor pkgs;
          defaultObserver = defaultObserver pkgs;
          defaultTrace = defaultTrace pkgs;
        };
      astLoweringPolicy =
        pkgs:
        import ./nix/ast-lowering-policy.nix {
          inherit pkgs;
          bootstrapRoot = ../../bootstrap;
          specExporter = specExporter pkgs;
          integerPolicy = nativeAstIntegerPolicy pkgs;
        };
      nativeAstLoweringPolicy = pkgs: (astLoweringPolicy pkgs).artifact;
      nativeAstLoweringPolicyVerification =
        pkgs: candidateCue:
        import ./nix/ast-lowering-policy-check.nix {
          inherit pkgs builderNames candidateCue;
          bootstrapRoot = ../../bootstrap;
          nativePolicy = astLoweringPolicy pkgs;
          integerPolicy = astIntegerPolicy pkgs;
          specExporter = specExporter pkgs;
          jsonExports = jsonExports pkgs;
          executor = executor pkgs;
          defaultObserver = defaultObserver pkgs;
          defaultTrace = defaultTrace pkgs;
        };
      astBuilders =
        pkgs:
        import ./nix/ast-builders.nix {
          inherit pkgs builderExportFixtures builderExportNames;
          bootstrapRoot = ../../bootstrap;
          specExporter = specExporter pkgs;
        };
      nativeBuilders = pkgs: (astBuilders pkgs).nativeBuilders;
      nativeBuilderVerification =
        pkgs: candidateCue:
        (astBuilders pkgs).verify {
          inherit candidateCue;
          jsonExports = jsonExports pkgs;
          executor = executor pkgs;
          defaultObserver = defaultObserver pkgs;
          defaultTrace = defaultTrace pkgs;
        };
      astAtom =
        pkgs:
        import ./nix/ast-atom.nix {
          inherit pkgs;
          bootstrapRoot = ../../bootstrap;
          specExporter = specExporter pkgs;
        };
      nativeAtom = pkgs: (astAtom pkgs).nativeAtom;
      nativeVerification =
        pkgs: candidateCue:
        (astAtom pkgs).verify {
          inherit candidateCue;
          jsonExports = jsonExports pkgs;
          executor = executor pkgs;
          defaultObserver = defaultObserver pkgs;
          defaultTrace = defaultTrace pkgs;
          astIntegerPolicySources = astIntegerPolicySources pkgs;
        };
      # These constructors are referenced by many verifiers and outputs.
      # Share their lazy values across those references within each system.
      shared = kolohelios-nix.lib.forEachSupportedSystem (
        { pkgs, ... }: {
          specExporter = makeSpecExporter pkgs;
          jsonExports = makeJsonExports pkgs pkgs.cue { };
          legacyCodegenSeed = seedBuilders.makeLegacyCodegenSeed {
            inherit pkgs clearArtifacts;
            bootstrapRoot = ../../bootstrap;
            rustPackage = rustPackage pkgs;
            bootstrapJson = jsonExports pkgs;
          };
          codegenSeed = seedBuilders.makeCodegenSeed {
            inherit pkgs;
            core = nativeCodegenCore pkgs;
            scan = nativeScanCodegen pkgs;
            unify = nativeUnifyCodegen pkgs;
            pratt = nativePrattCodegen pkgs;
            instruction = nativeInstructionCodegen pkgs;
          };
          executor = makeExecutor pkgs (jsonExports pkgs);
        }
      );
      sharedFor = pkgs: shared.${pkgs.stdenv.hostPlatform.system};
      specExporter = pkgs: (sharedFor pkgs).specExporter;
      jsonExports = pkgs: (sharedFor pkgs).jsonExports;
      legacyCodegenSeed = pkgs: (sharedFor pkgs).legacyCodegenSeed;
      codegenSeed = pkgs: (sharedFor pkgs).codegenSeed;
      executor = pkgs: (sharedFor pkgs).executor;
      cli =
        pkgs:
        import ./nix/cli-package.nix {
          inherit pkgs;
          executor = executor pkgs;
        };
      cliChecks =
        pkgs:
        import ./nix/cli-checks.nix {
          inherit pkgs;
          bootstrapRoot = ../../bootstrap;
          cli = cli pkgs;
          toolingRoot = ./.;
        };
    in
    {
      packages = kolohelios-nix.lib.forEachSupportedSystem (
        { pkgs, ... }: rec {
          default = executor pkgs;
          cuestacean = cli pkgs;
          cue-v018-candidate = import ./nix/cue-v018-candidate.nix { inherit pkgs; };
          cue-v018-candidate-delimiter-scanner-round-trip = delimiterScannerRoundTrip pkgs cue-v018-candidate;
          cue-v018-candidate-spec-closure = nativeVerification pkgs cue-v018-candidate;
          cue-v018-candidate-builder-family = nativeBuilderVerification pkgs cue-v018-candidate;
          cue-v018-candidate-demand-policies = nativeDemandPolicyVerification pkgs cue-v018-candidate;
          cue-v018-candidate-observer = import ./nix/cue-v018-candidate-observer.nix {
            inherit pkgs;
            candidate = cue-v018-candidate;
            observerSource = ../../bootstrap/oracles/default-observer;
          };
          # Diagnostic bundles: never dependencies of the production executor or seeds.
          cue-v018-candidate-exporter-census-reconciler = import ./nix/exporter-census-reconciler.nix {
            inherit pkgs;
          };
          cue-v018-candidate-exporter-raw-census = import ./nix/exporter-census-replay.nix {
            inherit pkgs;
            candidateCue = cue-v018-candidate;
            reviewedTests = specTests pkgs;
          };
          cue-v018-candidate-exporter-go-expectations = import ./nix/exporter-go-expectations.nix {
            inherit pkgs;
            candidateCue = cue-v018-candidate;
            rawCensus = cue-v018-candidate-exporter-raw-census;
          };
          cue-v018-candidate-exporter-pratt-adapter = import ./nix/exporter-pratt-adapter.nix {
            inherit pkgs;
            candidateCue = cue-v018-candidate;
            priorProfile = cue-v018-candidate-exporter-go-expectations;
            bootstrapRoot = ../../bootstrap;
          };
          cue-v018-candidate-exporter-binary-typed-adapter = import ./nix/exporter-binary-typed-adapter.nix {
            inherit pkgs;
            candidateCue = cue-v018-candidate;
            priorProfile = cue-v018-candidate-exporter-pratt-adapter;
          };
          cue-v018-candidate-exporter-live-effects-adapter = import ./nix/exporter-live-effects-adapter.nix {
            inherit pkgs;
            candidateCue = cue-v018-candidate;
            priorProfile = cue-v018-candidate-exporter-binary-typed-adapter;
          };
          cue-v018-candidate-exporter-native-effects-adapter =
            import ./nix/exporter-native-effects-adapter.nix
              {
                inherit pkgs;
                candidateCue = cue-v018-candidate;
                priorProfile = cue-v018-candidate-exporter-live-effects-adapter;
                bootstrapRoot = ../../bootstrap;
              };
          cue-v018-candidate-exporter-import-contexts-adapter =
            import ./nix/exporter-import-contexts-adapter.nix
              {
                inherit pkgs;
                candidateCue = cue-v018-candidate;
                priorProfile = cue-v018-candidate-exporter-native-effects-adapter;
              };
          cue-v018-candidate-exporter-native-owner-adapter = import ./nix/exporter-native-owner-adapter.nix {
            inherit pkgs;
            candidateCue = cue-v018-candidate;
            priorProfile = cue-v018-candidate-exporter-import-contexts-adapter;
          };
          cue-v018-candidate-exporter-native-runtime-adapter =
            import ./nix/exporter-native-runtime-adapter.nix
              {
                inherit pkgs;
                candidateCue = cue-v018-candidate;
                priorProfile = cue-v018-candidate-exporter-native-owner-adapter;
              };
          cue-v018-candidate-exporter-module-cohort-adapter =
            import ./nix/exporter-module-cohort-adapter.nix
              {
                inherit pkgs;
                candidateCue = cue-v018-candidate;
                priorProfile = cue-v018-candidate-exporter-native-runtime-adapter;
                bootstrapRoot = ../../bootstrap;
              };
          cue-v018-candidate-exporter-module-text-adapter = import ./nix/exporter-module-text-adapter.nix {
            inherit pkgs;
            candidateCue = cue-v018-candidate;
            priorProfile = cue-v018-candidate-exporter-module-cohort-adapter;
            bootstrapRoot = ../../bootstrap;
          };
          cue-v018-candidate-exporter-complete-policy-adapter =
            import ./nix/exporter-complete-policy-adapter.nix
              {
                inherit pkgs;
                candidateCue = cue-v018-candidate;
                priorProfile = cue-v018-candidate-exporter-module-text-adapter;
                bootstrapRoot = ../../bootstrap;
              };
          cue-v018-candidate-exporter-unary-replacement-adapter =
            import ./nix/exporter-unary-replacement-adapter.nix
              {
                inherit pkgs;
                candidateCue = cue-v018-candidate;
                priorProfile = cue-v018-candidate-exporter-complete-policy-adapter;
              };
          cue-v018-candidate-exporter-forward-backfill-adapter =
            import ./nix/exporter-forward-backfill-adapter.nix
              {
                inherit pkgs;
                candidateCue = cue-v018-candidate;
                priorProfile = cue-v018-candidate-exporter-unary-replacement-adapter;
              };
          cue-v018-candidate-exporter-module-shape-adapter = import ./nix/exporter-module-shape-adapter.nix {
            inherit pkgs;
            candidateCue = cue-v018-candidate;
            priorProfile = cue-v018-candidate-exporter-forward-backfill-adapter;
            bootstrapRoot = ../../bootstrap;
          };
          cue-v018-candidate-exporter-cursor-selection-adapter =
            import ./nix/exporter-cursor-selection-adapter.nix
              {
                inherit pkgs;
                candidateCue = cue-v018-candidate;
                priorProfile = cue-v018-candidate-exporter-module-shape-adapter;
              };
          cue-v018-candidate-exporter-qualification-adapter =
            import ./nix/exporter-qualification-adapter.nix
              {
                inherit pkgs;
                candidateCue = cue-v018-candidate;
                priorProfile = cue-v018-candidate-exporter-cursor-selection-adapter;
                bootstrapRoot = ../../bootstrap;
                reviewedLane = cue-v018-candidate-exporter-raw-census.reviewed;
              };
          cue-v018-candidate-exporter-semantic-drift = import ./nix/exporter-semantic-drift.nix {
            inherit pkgs;
            candidateCue = cue-v018-candidate;
            nativeExporter = specExporter pkgs;
            bootstrapRoot = ../../bootstrap;
          };
          cue-v018-candidate-exporter-typed-drift = import ./nix/exporter-typed-drift.nix {
            inherit pkgs;
            nativeExporter = specExporter pkgs;
            bootstrapRoot = ../../bootstrap;
          };
          cue-v018-candidate-exports = makeJsonExports pkgs cue-v018-candidate { };
          cue-v018-candidate-exports-pratt-meet = makeJsonExports pkgs cue-v018-candidate {
            prattMeetReference = jsonExports pkgs;
          };
          cue-v018-candidate-exports-decimal-meet = makeJsonExports pkgs cue-v018-candidate {
            prattMeetReference = jsonExports pkgs;
            decimalMeet = true;
          };
          cue-v018-candidate-exports-string-meet = makeJsonExports pkgs cue-v018-candidate {
            prattMeetReference = jsonExports pkgs;
            decimalMeet = true;
            stringMeet = true;
          };
          cue-v018-candidate-exports-instruction-meet = makeJsonExports pkgs cue-v018-candidate {
            prattMeetReference = jsonExports pkgs;
            decimalMeet = true;
            stringMeet = true;
            instructionMeet = true;
          };
          cue-v018-candidate-scan-codegen = nativeScannerVerification pkgs {
            cue = cue-v018-candidate;
            exports = cue-v018-candidate-exports-instruction-meet;
          };
          cue-v018-candidate-unify-codegen = nativeUnifierVerification pkgs {
            cue = cue-v018-candidate;
            exports = cue-v018-candidate-exports-instruction-meet;
          };
          cue-v018-candidate-pratt-codegen = nativePrattVerification pkgs {
            cue = cue-v018-candidate;
            exports = cue-v018-candidate-exports-instruction-meet;
          };
          # Only the complete #523 bundle replaces the reviewed regeneration input.
          cue-v018-candidate-executor = makeExecutor pkgs cue-v018-candidate-exports-instruction-meet;
          cue-v018-candidate-executor-check-oracle = import ./nix/executor-check-oracle.nix {
            inherit pkgs;
            executor = cue-v018-candidate-executor;
            goCue = cue-v018-candidate;
          };
          cue-v018-candidate-source = import ./nix/bootstrap-source-check.nix {
            inherit pkgs;
            goCue = cue-v018-candidate;
            executor = cue-v018-candidate-executor;
            sourceRoot = ../../bootstrap/source;
            candidateV018 = true;
          };
          cue-v018-candidate-ast-integer-policy = nativeAstIntegerPolicyVerification pkgs cue-v018-candidate;
          cue-v018-candidate-ast-lowering-policy = nativeAstLoweringPolicyVerification pkgs cue-v018-candidate;
          cue-v018-candidate-meta-lowering-policy = nativeMetaLoweringPolicyVerification pkgs cue-v018-candidate;
          cue-v018-candidate-instruction-binary-tables = nativeInstructionBinaryTablesVerification pkgs cue-v018-candidate;
          cue-v018-candidate-instruction-policy-effects-replay =
            import ./nix/instruction-policy-effects-replay.nix
              {
                inherit pkgs;
                candidateCue = cue-v018-candidate;
                nativeApi = cue-v018-candidate-instruction-runtime-preparation-replay.apiProbe;
                bootstrapRoot = ../../bootstrap;
              };
          cue-v018-candidate-instruction-policy-cohort-replay =
            import ./nix/instruction-policy-cohort-replay.nix
              {
                inherit pkgs;
                candidateCue = cue-v018-candidate;
                nativeApi = cue-v018-candidate-instruction-runtime-preparation-replay.apiProbe;
                nativeExporter = specExporter pkgs;
                bootstrapRoot = ../../bootstrap;
              };
          cue-v018-candidate-instruction-runtime-legacy-admission =
            import ./nix/instruction-runtime-legacy-replay.nix
              {
                inherit pkgs;
                candidateCue = cue-v018-candidate;
                bootstrapRoot = ../../bootstrap;
                admissionOnly = true;
              };
          cue-v018-candidate-instruction-runtime-legacy-replay =
            import ./nix/instruction-runtime-legacy-replay.nix
              {
                inherit pkgs;
                candidateCue = cue-v018-candidate;
                bootstrapRoot = ../../bootstrap;
              };
          cue-v018-candidate-instruction-runtime-preparation-replay =
            import ./nix/instruction-runtime-preparation-replay.nix
              {
                inherit pkgs;
                candidateCue = cue-v018-candidate;
                nativeExporter = specExporter pkgs;
                bootstrapRoot = ../../bootstrap;
              };
          cue-v018-candidate-instruction-runtime-native-replay =
            import ./nix/instruction-runtime-native-replay.nix
              {
                inherit pkgs;
                candidateCue = cue-v018-candidate;
                nativeExporter = specExporter pkgs;
                bootstrapRoot = ../../bootstrap;
              };
          cue-v018-candidate-instruction-runtime-live-replay =
            import ./nix/instruction-runtime-live-replay.nix
              {
                inherit pkgs;
                candidateCue = cue-v018-candidate;
                bootstrapRoot = ../../bootstrap;
              };
          cue-v018-candidate-instruction-runtime-backfill-replay =
            import ./nix/instruction-runtime-backfill-replay.nix
              {
                inherit pkgs;
                candidateCue = cue-v018-candidate;
                bootstrapRoot = ../../bootstrap;
              };
          cue-v018-candidate-instruction-runtime-selection-replay =
            import ./nix/instruction-runtime-selection-replay.nix
              {
                inherit pkgs;
                candidateCue = cue-v018-candidate;
                bootstrapRoot = ../../bootstrap;
              };
          cue-v018-candidate-instruction-binary-import-replay =
            import ./nix/instruction-binary-import-replay.nix
              {
                inherit pkgs;
                candidateCue = cue-v018-candidate;
                nativeApi = cue-v018-candidate-instruction-runtime-preparation-replay.apiProbe;
                bootstrapRoot = ../../bootstrap;
              };
          cue-v018-candidate-instruction-binary-effects-replay =
            import ./nix/instruction-binary-effects-replay.nix
              {
                inherit pkgs;
                candidateCue = cue-v018-candidate;
                nativeExporter = specExporter pkgs;
                bootstrapRoot = ../../bootstrap;
              };
          cue-v018-candidate-instruction-binary-backfill-replay =
            import ./nix/instruction-binary-backfill-replay.nix
              {
                inherit pkgs;
                candidateCue = cue-v018-candidate;
                bootstrapRoot = ../../bootstrap;
              };
          cue-v018-candidate-instruction-binary-typed-replay =
            import ./nix/instruction-binary-backfill-replay.nix
              {
                inherit pkgs;
                candidateCue = cue-v018-candidate;
                bootstrapRoot = ../../bootstrap;
                compiler = nativeInstructionCodegen pkgs;
              };
          cue-v018-candidate-instruction-binary-runtime = nativeInstructionBinaryRuntimeVerification pkgs cue-v018-candidate;
          cue-v018-candidate-instruction-core-cases = nativeInstructionCoreCasesVerification pkgs cue-v018-candidate;
          cue-v018-candidate-instruction-core-effects-replay =
            import ./nix/instruction-core-effects-replay.nix
              {
                inherit pkgs;
                candidateCue = cue-v018-candidate;
                nativeApi = cue-v018-candidate-instruction-runtime-preparation-replay.apiProbe;
                bootstrapRoot = ../../bootstrap;
              };
          cue-v018-candidate-instruction-core-import-replay =
            import ./nix/instruction-core-import-replay.nix
              {
                inherit pkgs;
                candidateCue = cue-v018-candidate;
                nativeApi = cue-v018-candidate-instruction-runtime-preparation-replay.apiProbe;
                bootstrapRoot = ../../bootstrap;
              };
          cue-v018-candidate-instruction-core-opcode-replay =
            import ./nix/instruction-core-opcode-replay.nix
              {
                inherit pkgs;
                candidateCue = cue-v018-candidate;
                bootstrapRoot = ../../bootstrap;
              };
          cue-v018-candidate-instruction-core-backfill-replay =
            import ./nix/instruction-core-opcode-replay.nix
              {
                inherit pkgs;
                candidateCue = cue-v018-candidate;
                bootstrapRoot = ../../bootstrap;
                backfill = true;
              };
          cue-v018-candidate-instruction-core-typed-replay = import ./nix/instruction-core-opcode-replay.nix {
            inherit pkgs;
            candidateCue = cue-v018-candidate;
            bootstrapRoot = ../../bootstrap;
            compiler = nativeInstructionCodegen pkgs;
          };
          cue-v018-candidate-instruction-lowering-policy = nativeInstructionLoweringPolicyVerification pkgs cue-v018-candidate;
          cue-v018-candidate-instruction-module = nativeInstructionModuleVerification pkgs cue-v018-candidate;
          cue-v018-candidate-instruction-module-shape-replay =
            import ./nix/instruction-module-shape-replay.nix
              {
                inherit pkgs;
                candidateCue = cue-v018-candidate;
                nativeExporter = specExporter pkgs;
                bootstrapRoot = ../../bootstrap;
              };
          cue-v018-candidate-instruction-module-hybrid-replay =
            import ./nix/instruction-module-hybrid-replay.nix
              {
                inherit pkgs;
                candidateCue = cue-v018-candidate;
                nativeExporter = specExporter pkgs;
                bootstrapRoot = ../../bootstrap;
              };
          cue-v018-candidate-instruction-module-effects-replay =
            import ./nix/instruction-module-effects-replay.nix
              {
                inherit pkgs;
                candidateCue = cue-v018-candidate;
                nativeExporter = specExporter pkgs;
                bootstrapRoot = ../../bootstrap;
              };
          cue-v018-candidate-instruction-module-cohort-replay =
            import ./nix/instruction-module-cohort-replay.nix
              {
                inherit pkgs;
                candidateCue = cue-v018-candidate;
                nativeExporter = specExporter pkgs;
                bootstrapRoot = ../../bootstrap;
              };
          cue-v018-candidate-instruction-module-backfill-replay =
            import ./nix/instruction-module-backfill-replay.nix
              {
                inherit pkgs;
                candidateCue = cue-v018-candidate;
                nativeExporter = specExporter pkgs;
                bootstrapRoot = ../../bootstrap;
              };
          cue-v018-candidate-instruction-module-controls = nativeInstructionModuleControlsVerification pkgs cue-v018-candidate;
          cue-v018-candidate-instruction-cursor-selection-replay =
            import ./nix/instruction-cursor-selection-replay.nix
              {
                inherit pkgs;
                candidateCue = cue-v018-candidate;
                nativeExporter = specExporter pkgs;
                bootstrapRoot = ../../bootstrap;
              };
          cue-v018-candidate-instruction-cursor-negatives-replay =
            import ./nix/instruction-cursor-negatives-replay.nix
              {
                inherit pkgs;
                candidateCue = cue-v018-candidate;
                nativeExporter = specExporter pkgs;
                bootstrapRoot = ../../bootstrap;
              };
          cue-v018-candidate-instruction-cursor-phase-replay =
            import ./nix/instruction-cursor-phase-replay.nix
              {
                inherit pkgs;
                candidateCue = cue-v018-candidate;
                bootstrapRoot = ../../bootstrap;
              };
          cue-v018-candidate-instruction-module-text = nativeInstructionModuleTextVerification pkgs cue-v018-candidate;
          cue-v018-candidate-instruction-module-text-replay =
            import ./nix/instruction-module-text-replay.nix
              {
                inherit pkgs;
                candidateCue = cue-v018-candidate;
                nativeExporter = specExporter pkgs;
                bootstrapRoot = ../../bootstrap;
              };
          cue-v018-candidate-instruction-staging-contract = import ./nix/instruction-staging-contract.nix {
            inherit pkgs;
            bootstrapRoot = ../../bootstrap;
          };
          cue-v018-candidate-instruction-operand-cases = nativeInstructionOperandCasesVerification pkgs cue-v018-candidate;
          cue-v018-candidate-instruction-selected-r-api =
            import ./nix/instruction-owner-selection-replay.nix
              {
                inherit pkgs;
                candidateCue = cue-v018-candidate;
                nativeExporter = specExporter pkgs;
                bootstrapRoot = ../../bootstrap;
                selectedRApiOnly = true;
              };
          cue-v018-candidate-instruction-owner-selection-replay =
            import ./nix/instruction-owner-selection-replay.nix
              {
                inherit pkgs;
                candidateCue = cue-v018-candidate;
                nativeExporter = specExporter pkgs;
                bootstrapRoot = ../../bootstrap;
              };
          cue-v018-candidate-instruction-group-live-replay = import ./nix/instruction-group-live-replay.nix {
            inherit pkgs;
            candidateCue = cue-v018-candidate;
            bootstrapRoot = ../../bootstrap;
          };
          cue-v018-candidate-instruction-group-native-replay =
            import ./nix/instruction-group-native-replay.nix
              {
                inherit pkgs;
                candidateCue = cue-v018-candidate;
                nativeExporter = specExporter pkgs;
                bootstrapRoot = ../../bootstrap;
              };
          cue-v018-candidate-instruction-group-backfill-replay =
            import ./nix/instruction-group-backfill-replay.nix
              {
                inherit pkgs;
                candidateCue = cue-v018-candidate;
                bootstrapRoot = ../../bootstrap;
              };
          cue-v018-candidate-instruction-group-legacy-admission =
            import ./nix/instruction-group-legacy-replay.nix
              {
                inherit pkgs;
                candidateCue = cue-v018-candidate;
                bootstrapRoot = ../../bootstrap;
                admissionOnly = true;
              };
          cue-v018-candidate-instruction-group-legacy-replay =
            import ./nix/instruction-group-legacy-replay.nix
              {
                inherit pkgs;
                candidateCue = cue-v018-candidate;
                bootstrapRoot = ../../bootstrap;
              };
          cue-v018-candidate-instruction-right-field = nativeInstructionRightFieldVerification pkgs cue-v018-candidate;
          cue-v018-candidate-instruction-right-field-legacy-admission =
            import ./nix/instruction-right-field-legacy-replay.nix
              {
                inherit pkgs;
                candidateCue = cue-v018-candidate;
                bootstrapRoot = ../../bootstrap;
                admissionOnly = true;
              };
          cue-v018-candidate-instruction-right-field-legacy-replay =
            import ./nix/instruction-right-field-legacy-replay.nix
              {
                inherit pkgs;
                candidateCue = cue-v018-candidate;
                bootstrapRoot = ../../bootstrap;
              };
          cue-v018-candidate-instruction-right-field-selection-replay =
            import ./nix/instruction-right-field-selection-replay.nix
              {
                inherit pkgs;
                candidateCue = cue-v018-candidate;
                nativeExporter = specExporter pkgs;
                bootstrapRoot = ../../bootstrap;
              };
          cue-v018-candidate-instruction-right-field-backfill-replay =
            import ./nix/instruction-right-field-backfill-replay.nix
              {
                inherit pkgs;
                candidateCue = cue-v018-candidate;
                bootstrapRoot = ../../bootstrap;
              };
          cue-v018-candidate-instruction-right-operand = nativeInstructionRightOperandVerification pkgs cue-v018-candidate;
          cue-v018-candidate-instruction-r-native-replay = import ./nix/instruction-r-native-replay.nix {
            inherit pkgs;
            candidateCue = cue-v018-candidate;
            nativeExporter = specExporter pkgs;
            bootstrapRoot = ../../bootstrap;
          };
          cue-v018-candidate-instruction-r-legacy-mask-replay =
            import ./nix/instruction-r-backfill-replay.nix
              {
                inherit pkgs;
                candidateCue = cue-v018-candidate;
                bootstrapRoot = ../../bootstrap;
                legacyMasks = true;
              };
          cue-v018-candidate-instruction-r-phases-replay = import ./nix/instruction-r-phases-replay.nix {
            inherit pkgs;
            candidateCue = cue-v018-candidate;
            bootstrapRoot = ../../bootstrap;
          };
          cue-v018-candidate-instruction-r-backfill-replay = import ./nix/instruction-r-backfill-replay.nix {
            inherit pkgs;
            candidateCue = cue-v018-candidate;
            bootstrapRoot = ../../bootstrap;
          };
          cue-v018-candidate-instruction-unary-replacement-replay =
            import ./nix/instruction-unary-replacement-replay.nix
              {
                inherit pkgs;
                candidateCue = cue-v018-candidate;
                nativeApi = cue-v018-candidate-instruction-runtime-preparation-replay.apiProbe;
                nativeExporter = specExporter pkgs;
                bootstrapRoot = ../../bootstrap;
              };
          cue-v018-candidate-instruction-unary-tables = nativeInstructionUnaryTablesVerification pkgs cue-v018-candidate;
          cue-v018-candidate-pratt-tables = nativePrattTablesVerification pkgs cue-v018-candidate;
          cue-v018-candidate-pratt-guards-replay = import ./nix/pratt-guards-replay.nix {
            inherit pkgs;
            candidateCue = cue-v018-candidate;
            nativeExporter = specExporter pkgs;
            bootstrapRoot = ../../bootstrap;
          };
          cue-v018-candidate-pratt-slots-replay = import ./nix/pratt-slots-replay.nix {
            inherit pkgs;
            candidateCue = cue-v018-candidate;
            nativeExporter = specExporter pkgs;
            bootstrapRoot = ../../bootstrap;
          };
          cue-v018-candidate-pratt-owners-replay = import ./nix/pratt-owners-replay.nix {
            inherit pkgs;
            candidateCue = cue-v018-candidate;
            nativeExporter = specExporter pkgs;
            bootstrapRoot = ../../bootstrap;
          };
          cue-v018-candidate-pratt-context-operands = import ./nix/pratt-consumer-replay.nix {
            inherit pkgs;
            candidateCue = cue-v018-candidate;
            nativeExporter = specExporter pkgs;
            bootstrapRoot = ../../bootstrap;
            contextOperands = true;
          };
          cue-v018-candidate-pratt-consumer-replay = import ./nix/pratt-consumer-replay.nix {
            inherit pkgs;
            candidateCue = cue-v018-candidate;
            nativeExporter = specExporter pkgs;
            bootstrapRoot = ../../bootstrap;
          };
          cue-v018-candidate-pratt-owner-phase-replay = import ./nix/pratt-owner-phase-replay.nix {
            inherit pkgs;
            candidateCue = cue-v018-candidate;
            bootstrapRoot = ../../bootstrap;
          };
          cue-v018-candidate-pratt-lowering-policy = nativePrattLoweringPolicyVerification pkgs cue-v018-candidate;
          cue-v018-candidate-pratt-minima = nativePrattMinimaVerification pkgs cue-v018-candidate;
          cue-v018-candidate-primary-minima = nativePrimaryMinimaVerification pkgs cue-v018-candidate;
          cue-v018-candidate-primary-control-minima = nativePrimaryControlMinimaVerification pkgs cue-v018-candidate;
          cue-v018-candidate-slice-lower = nativeSliceLowerVerification pkgs cue-v018-candidate;
          cue-v018-candidate-pratt-profile = prattProfileCheck pkgs {
            goCue = cue-v018-candidate;
            candidateV018 = true;
          };
          cue-v018-candidate-scan-lowering-policy = nativeScanLoweringPolicyVerification pkgs cue-v018-candidate;
          cue-v018-candidate-unify-lowering-policy = nativeUnifyLoweringPolicyVerification pkgs cue-v018-candidate;
          cue-v018-candidate-values = import ./nix/bootstrap-values-check.nix {
            inherit pkgs;
            goCue = cue-v018-candidate;
            executor = cue-v018-candidate-executor;
            jsonExports = cue-v018-candidate-exports-instruction-meet;
            upstreamRoot = ../../bootstrap/tests/upstream;
            name = "cue-v018-candidate-values";
          };
          cue-v018-candidate-cuestacean = import ./nix/cli-package.nix {
            inherit pkgs;
            executor = cue-v018-candidate-executor;
          };
          cue-v018-candidate-cli-parity = (cliChecks pkgs).candidateParity {
            candidateCli = cue-v018-candidate-cuestacean;
            candidateCue = cue-v018-candidate;
          };
          # Replay the build's seed generation against the independent Rust goldens.
          cue-v018-candidate-codegen =
            makeCodegenCheck pkgs (codegenSeed pkgs)
              cue-v018-candidate-exports-instruction-meet;
          exports = jsonExports pkgs;
          spec-export = specExporter pkgs;
          native-ast-atom = nativeAtom pkgs;
          native-ast-builders = nativeBuilders pkgs;
          native-demand-policies = nativeDemandPolicies pkgs;
          native-ast-integer-policy = nativeAstIntegerPolicy pkgs;
          native-ast-lowering-policy = nativeAstLoweringPolicy pkgs;
          native-meta-lowering-policy = nativeMetaLoweringPolicy pkgs;
          native-unify-lowering-policy = nativeUnifyLoweringPolicy pkgs;
          native-scan-lowering-policy = nativeScanLoweringPolicy pkgs;
          native-instruction-core-cases = nativeInstructionCoreCases pkgs;
          native-instruction-right-field = nativeInstructionRightField pkgs;
          native-instruction-right-operand = nativeInstructionRightOperand pkgs;
          native-instruction-operand-cases = nativeInstructionOperandCases pkgs;
          native-instruction-binary-runtime = nativeInstructionBinaryRuntime pkgs;
          native-instruction-binary-tables = nativeInstructionBinaryTables pkgs;
          native-instruction-unary-tables = nativeInstructionUnaryTables pkgs;
          native-instruction-module = nativeInstructionModule pkgs;
          native-instruction-lowering-policy = nativeInstructionLoweringPolicy pkgs;
          native-instruction-module-text = nativeInstructionModuleText pkgs;
          native-instruction-module-controls = nativeInstructionModuleControls pkgs;
          native-slice-lower = nativeSliceLower pkgs;
          native-record-minimum = nativePrimaryMinimum pkgs "record";
          native-conjunction-minimum = nativePrimaryMinimum pkgs "conjunction";
          native-primary-bound-minimum = nativePrimaryMinimum pkgs "primary-bound";
          native-primary-call-minimum = nativePrimaryMinimum pkgs "primary-call";
          native-primary-list-minimum = nativePrimaryMinimum pkgs "primary-list";
          native-pratt-tables = nativePrattTables pkgs;
          native-pratt-lowering-policy = nativePrattLoweringPolicy pkgs;
          native-file-pratt-lowering = nativePrattProfilePolicy pkgs "file";
          native-vet-pratt-lowering = nativePrattProfilePolicy pkgs "vet";
          native-codegen-core = nativeCodegenCore pkgs;
          native-scan-codegen = nativeScanCodegen pkgs;
          native-unify-codegen = nativeUnifyCodegen pkgs;
          native-pratt-codegen = nativePrattCodegen pkgs;
          native-instruction-codegen = nativeInstructionCodegen pkgs;
          default-observer = defaultObserver pkgs;
          default-trace = defaultTrace pkgs;
        }
      );

      apps = kolohelios-nix.lib.forEachSupportedSystem (
        { pkgs, ... }:
        {
          cuestacean = {
            type = "app";
            program = "${cli pkgs}/bin/cuestacean";
            meta.description = "Export a bounded CUE expression as JSON";
          };
          generated = {
            type = "app";
            program = "${executor pkgs}/bin/bootstrap-generated";
            meta.description = "Evaluate JSON with the CUE-defined rules compiled into Rust";
          };
          source = {
            type = "app";
            program = "${executor pkgs}/bin/bootstrap-source";
            meta.description = "Evaluate the bootstrap decimal integer expression subset";
          };
        }
      );

      devShells = kolohelios-nix.lib.forEachSupportedSystem (
        { system, pkgs, ... }:
        import ./nix/dev-shells.nix {
          inherit pkgs;
          shakaPackage = shaka.packages.${system}.default;
          workflowPackages = kolohelios-nix.lib.workflowPackages pkgs;
          bootstrapJson = jsonExports pkgs;
          demandPolicies = nativeDemandPolicies pkgs;
          defaultObserver = defaultObserver pkgs;
          defaultTrace = defaultTrace pkgs;
        }
      );

      checks = kolohelios-nix.lib.forEachSupportedSystem (
        { pkgs, ... }:
        {
          bootstrap-executor = executor pkgs;
          bootstrap-research = import ./nix/executor-research-check.nix {
            inherit pkgs;
            bootstrapRoot = ../../bootstrap;
            executor = executor pkgs;
            demandPolicies = nativeDemandPolicies pkgs;
            defaultObserver = defaultObserver pkgs;
            defaultTrace = defaultTrace pkgs;
          };
          inherit (cliChecks pkgs) upstream-corpus-inventory upstream-conformance cuestacean-cli;
          markdown-links = import ./nix/markdown-links-check.nix {
            inherit pkgs;
            root = ../..;
            checker = ./check-markdown-links.py;
          };
          shell-quality = import ./nix/shell-quality-check.nix {
            inherit pkgs;
            root = ../..;
          };
          slice-lower-provider-bats = import ./nix/slice-lower-provider-bats.nix {
            inherit pkgs;
            provider = ./slice-lower-provider.sh;
            suite = ./slice-lower-provider.bats;
          };
          native-spec-tests = specTests pkgs;
          delimiter-scanner-round-trip = delimiterScannerRoundTrip pkgs null;
          default-observer = defaultObserverVerification pkgs;
          native-spec-closure = nativeVerification pkgs null;
          native-builder-family = nativeBuilderVerification pkgs null;
          native-demand-policies = nativeDemandPolicyVerification pkgs null;
          native-ast-integer-policy = nativeAstIntegerPolicyVerification pkgs null;
          native-ast-lowering-policy = nativeAstLoweringPolicyVerification pkgs null;
          native-meta-lowering-policy = nativeMetaLoweringPolicyVerification pkgs null;
          native-unify-lowering-policy = nativeUnifyLoweringPolicyVerification pkgs null;
          native-scan-lowering-policy = nativeScanLoweringPolicyVerification pkgs null;
          native-instruction-core-cases = nativeInstructionCoreCasesVerification pkgs null;
          native-instruction-right-field = nativeInstructionRightFieldVerification pkgs null;
          native-instruction-right-operand = nativeInstructionRightOperandVerification pkgs null;
          native-instruction-operand-cases = nativeInstructionOperandCasesVerification pkgs null;
          native-instruction-binary-runtime = nativeInstructionBinaryRuntimeVerification pkgs null;
          native-instruction-binary-tables = nativeInstructionBinaryTablesVerification pkgs null;
          native-instruction-unary-tables = nativeInstructionUnaryTablesVerification pkgs null;
          native-instruction-module = nativeInstructionModuleVerification pkgs null;
          native-instruction-lowering-policy = nativeInstructionLoweringPolicyVerification pkgs null;
          native-instruction-module-text = nativeInstructionModuleTextVerification pkgs null;
          native-instruction-module-controls = nativeInstructionModuleControlsVerification pkgs null;
          native-slice-lower = nativeSliceLowerVerification pkgs null;
          native-primary-minima = nativePrimaryMinimaVerification pkgs null;
          primary-minima-runtime = primaryMinimaRuntime pkgs;
          native-primary-control-minima = nativePrimaryControlMinimaVerification pkgs null;
          primary-control-minima-runtime = primaryControlMinimaRuntime pkgs;
          native-pratt-minima = nativePrattMinimaVerification pkgs null;
          pratt-minima-runtime-base = prattMinimaRuntime pkgs "base";
          pratt-minima-runtime-index = prattMinimaRuntime pkgs "index";
          pratt-minima-runtime-slice = prattMinimaRuntime pkgs "slice";
          native-pratt-tables = nativePrattTablesVerification pkgs null;
          native-pratt-lowering-policy = nativePrattLoweringPolicyVerification pkgs null;
          native-pratt-profile-policies = prattProfileCheck pkgs { };
          native-codegen-core = nativeCoreVerification pkgs;
          native-scan-codegen = nativeScannerVerification pkgs null;
          native-unify-codegen = nativeUnifierVerification pkgs null;
          native-pratt-codegen = nativePrattVerification pkgs null;
          native-instruction-codegen = nativeInstructionVerification pkgs;
          bootstrap-codegen = makeCodegenCheck pkgs (executor pkgs) (jsonExports pkgs);
          bootstrap-source = import ./nix/bootstrap-source-check.nix {
            inherit pkgs;
            goCue = pkgs.cue;
            executor = executor pkgs;
            sourceRoot = ../../bootstrap/source;
          };
          bootstrap-values = import ./nix/bootstrap-values-check.nix {
            inherit pkgs;
            goCue = pkgs.cue;
            executor = executor pkgs;
            jsonExports = jsonExports pkgs;
            upstreamRoot = ../../bootstrap/tests/upstream;
          };
          bootstrap-export = jsonExports pkgs;
        }
      );

      formatter = kolohelios-nix.formatter;
    };
}
