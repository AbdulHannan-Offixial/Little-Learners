import { Component, type ErrorInfo, type ReactNode } from "react";
import { Mascot } from "./shell/Mascot";

type Props = { onSkip: () => void; children: ReactNode };
type State = { hasError: boolean };

/** Catches a crashing block and offers Skip instead of blanking the lesson. */
export class BlockGuard extends Component<Props, State> {
  state: State = { hasError: false };

  static getDerivedStateFromError(): State {
    return { hasError: true };
  }

  componentDidCatch(error: Error, info: ErrorInfo) {
    console.error("BlockGuard caught:", error, info);
  }

  render() {
    if (this.state.hasError) {
      return (
        <div className="card block-guard">
          <div className="block-guard-mascot">
            <Mascot mood="oops" size="md" />
          </div>
          <div className="block-guard-text" role="alert">
            Oops, this activity did not load. Let's skip it!
          </div>
          <button type="button" className="btn block-guard-skip" onClick={this.props.onSkip}>
            Skip
          </button>
        </div>
      );
    }
    return this.props.children;
  }
}
