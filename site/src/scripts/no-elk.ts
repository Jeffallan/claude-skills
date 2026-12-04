// The docs site uses Dagre, so exclude elkjs from the published bundle.
export default class ELK {
  constructor() {
    throw new Error('The ELK layout is not included in the docs site. Use the Dagre layout.');
  }
}
